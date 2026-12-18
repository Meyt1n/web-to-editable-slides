"""Edit a hashed PPTX snapshot, preserving untouched package parts verbatim."""
import argparse
from collections import Counter
from io import BytesIO
import json
import math
from pathlib import Path
import posixpath
import re
from zipfile import ZipFile, ZIP_DEFLATED, BadZipFile

from lxml import etree as ET
from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.oxml.ns import qn
from pptx.util import Pt

from check_pptx import inspect
from template_pack import inside
from visual_check import sha, analyze
from picture_fit import crop_cover, validate_fit


def parse(data):
    return ET.fromstring(data, ET.XMLParser(resolve_entities=False, no_network=True))


def xml(node):
    return ET.tostring(node, xml_declaration=True, encoding='UTF-8', standalone=True)


def rebuild(archive, changes):
    out = BytesIO()
    with ZipFile(out, 'w', ZIP_DEFLATED) as result:
        for name in archive.namelist():
            result.writestr(name, changes[name] if name in changes else archive.read(name))
        for name in changes.keys() - set(archive.namelist()):
            result.writestr(name, changes[name])
    out.seek(0)
    return out


def index1(value):
    if type(value) is not int or value < 1:
        raise ValueError('Expected a positive 1-based index')
    return value-1


def is_slot(s):
    return (s.is_placeholder and s.placeholder_format.type == PP_PLACEHOLDER.PICTURE
            and s._element.tag == qn('p:sp'))


def inventory(path):
    prs = Presentation(path)
    pages = []
    for index, slide in enumerate(prs.slides,1):
        objects = []
        for s in slide.shapes:
            item = dict(id=s.shape_id, name=s.name, type=str(s.shape_type),
                        bounds=[round(v.pt,3) if v is not None else None
                                for v in (s.left,s.top,s.width,s.height)])
            if is_slot(s):
                item['type'] = 'picture_slot'
            elif s.has_table:
                item['rows'] = [[cell.text for cell in r.cells] for r in s.table.rows]
            elif s.has_chart:
                item['series'] = [dict(name=v.name, values=list(v.values)) for v in s.chart.series]
            elif s.has_text_frame:
                item['text'] = s.text
            objects.append(item)
        notes = slide.notes_slide.notes_text_frame if slide.has_notes_slide else None
        pages.append(dict(page=index,objects=objects,notes=notes.text if notes is not None else None))
    return dict(source_sha256=sha(path),pages=pages)


def replace_run(frame, old, new):
    if not isinstance(old,str) or not old or not isinstance(new,str) or any(c in new for c in '\r\n\v'):
        raise ValueError('Use a nonempty original and single-line replacement')
    runs = [r for p in frame.paragraphs for r in p.runs if old in r.text]
    if len(runs)!=1 or frame.text.count(old)!=1:
        raise ValueError('Text must occur once in one run. Check latest text and rich formatting.')
    runs[0].text = runs[0].text.replace(old,new,1)


def patch_picture(slide,s,op,base,changes,content_types):
    fit = dict(mode=op.get('fit','contain'))
    if 'anchor' in op:
        fit['anchor'] = op['anchor']
    validate_fit(fit)
    data = inside(base,op['file']).read_bytes()
    with Image.open(BytesIO(data)) as image:
        if image.format not in ('JPEG','PNG'):
            raise ValueError('Use PNG or JPEG')
        iw,ih = image.size
        image.verify()
    x,y,w,h,rotation = s.left,s.top,s.width,s.height,s.rotation
    if is_slot(s):
        if s.text.strip():
            raise ValueError('Picture slot contains text')
        name = s.name
        s = s.insert_picture(BytesIO(data))
        s.name = name
    elif s._element.tag == qn('p:pic'):
        if s._element.xpath('.//a:blip/a:extLst') or s._element.xpath('.//a:blip/@r:link'):
            raise ValueError('Linked or extended pictures require manual inspection')
        _, rid = slide.part.get_or_add_image_part(BytesIO(data))
        s._element.blipFill.blip.set(qn('r:embed'),rid)
    else:
        raise ValueError('Select an embedded picture or picture slot')
    rid = s._element.blipFill.blip.get(qn('r:embed'))
    part = slide.part.related_part(rid)
    name = str(part.partname)
    changes[name.lstrip('/')] = part.blob
    if not any(c.get('PartName')==name or c.get('Extension')==name.rsplit('.',1)[1] for c in content_types):
        ET.SubElement(content_types, '{'+content_types.nsmap[None]+'}Override',
                      PartName=name,ContentType=part.content_type)
        changes['[Content_Types].xml'] = xml(content_types)
    rel = slide.part.partname.rels_uri.lstrip('/')
    changes[rel] = slide.part.rels.xml
    s.crop_left = s.crop_right = s.crop_top = s.crop_bottom = 0
    if op.get('fit','contain') == 'cover':
        crop_cover(s,iw,ih,w,h,fit)
    elif op.get('fit','contain') == 'contain':
        scale = min(w/iw,h/ih)
        x,y = x+(w-iw*scale)/2,y+(h-ih*scale)/2
        w,h = iw*scale,ih*scale
    else:
        raise ValueError('Unknown fit')
    s.left,s.top,s.width,s.height = map(round,(x,y,w,h))
    s.rotation = rotation


def target_counts(archive):
    counts = Counter()
    for path in archive.namelist():
        if path.endswith('.rels'):
            folder = posixpath.dirname(posixpath.dirname(path))
            for r in parse(archive.read(path)):
                if r.get('TargetMode') != 'External':
                    counts[posixpath.normpath(posixpath.join(folder,r.get('Target'))).lstrip('/')] += 1
    return counts


def patch_point(shape,op,changes,counts):
    """Only literal numeric cells in an unshared Sheet1 workbook, never formulas."""
    chart = shape.chart
    part = chart.part
    name = str(part.partname).lstrip('/')
    links = [rel for rel in part.rels.values() if rel.reltype.endswith('/package')]
    if len(links)!=1 or links[0].is_external:
        raise ValueError('Expected a single embedded workbook')
    book = links[0].target_part
    book_name = str(book.partname).lstrip('/')
    if counts[name]!=1 or counts[book_name]!=1 or not book_name.endswith('.xlsx'):
        raise ValueError('Shared chart or workbook cannot be edited in place')
    # A slide may contain two graphic frames with the same relationship id.
    slide = shape.part
    chart_refs = [slide.related_part(rid) for rid in slide._element.xpath('.//c:chart/@r:id')]
    if chart_refs.count(part) != 1:
        raise ValueError('Multiple objects reference the same chart')
    series = chart.series[index1(op['series'])]
    idx = index1(op['point'])
    refs = series._ser.xpath('./c:val/c:numRef | ./c:yVal/c:numRef')
    if len(refs)!=1:
        raise ValueError('Expected a numeric series')
    formula = refs[0].find(qn('c:f')).text
    match = re.fullmatch(r"(?:Sheet1|'Sheet1')!\$([A-Z]+)\$(\d+)(?::\$\1\$(\d+))?",formula)
    if not match or int(match[2])+idx > int(match[3] or match[2]):
        raise ValueError('Only a simple Sheet1 vertical series is supported')
    cell = match[1]+str(int(match[2])+idx)
    cached = refs[0].findall(f'./{{*}}numCache/{{*}}pt[@idx="{idx}"]/{{*}}v')
    if len(cached)!=1:
        raise ValueError('Missing numeric point')
    with ZipFile(BytesIO(changes.get(book_name,book.blob))) as workbook:
        sheets = parse(workbook.read('xl/workbook.xml')).findall('.//{*}sheet')
        if len(sheets)!=1 or sheets[0].get('name')!='Sheet1':
            raise ValueError('Only a single Sheet1 workbook is supported')
        path = 'xl/worksheets/sheet1.xml'
        tree = parse(workbook.read(path))
        target = tree.find(f'.//{{*}}c[@r="{cell}"]')
        if target is None or target.get('t','n')!='n' or target.find('{*}f') is not None:
            raise ValueError('Cannot overwrite a formula or non-numeric cell')
        value = target.find('{*}v')
        if value is None or not all(type(op[k]) in (int,float) and math.isfinite(op[k]) for k in ['old','value']):
            raise ValueError('Expected numeric values')
        if float(value.text)!=op['old'] or float(cached[0].text)!=op['old']:
            raise ValueError('Workbook or chart changed')
        value.text = cached[0].text = str(op['value'])
        changes[book_name] = rebuild(workbook,{path:xml(tree)}).getvalue()
    changes[name] = part.blob


FIELDS = {'text': {'old','value'}, 'cell': {'row','column','old','value'},
          'picture': {'file','fit','anchor'}, 'bounds': {'bounds'},
          'point': {'series','point','old','value'}, 'notes': {'old','value'}}


def edit(source,plan,base,output=None):
    source = Path(source)
    if source.suffix.lower()!='.pptx' or (output and (output.exists() or output.suffix.lower()!='.pptx')):
        raise ValueError('Use a .pptx source and a fresh .pptx output path')
    if set(plan)!={'source_sha256','operations'} or plan['source_sha256']!=sha(source):
        raise ValueError('Check the latest source and its SHA-256 before editing')
    if not isinstance(plan['operations'],list) or not plan['operations']:
        raise ValueError('Expected operations')
    prs = Presentation(source)
    changes, pages, visible_pages = {}, set(), set()
    with ZipFile(source) as archive:
        if any(n.startswith('_xmlsignatures/') for n in archive.namelist()):
            raise ValueError('Do not invalidate a signed package')
        types = parse(archive.read('[Content_Types].xml'))
        counts = target_counts(archive)
        for op in plan['operations']:
            kind = op['op']
            if kind not in FIELDS or set(op)-FIELDS[kind]-{'page','name','id','op'}:
                raise ValueError('Unsupported operation or keys')
            slide = prs.slides[index1(op['page'])]
            pages.add(op['page'])
            if kind == 'notes':
                if 'name' in op or 'id' in op or not slide.has_notes_slide:
                    raise ValueError('Select an existing notes body by page only')
                notes = slide.notes_slide
                name = str(notes.part.partname).lstrip('/')
                if counts[name] != 1 or notes.notes_text_frame is None:
                    raise ValueError('Missing or shared notes body')
                replace_run(notes.notes_text_frame,op['old'],op['value'])
                changes[name] = notes.part.blob
                continue
            if not ('name' in op or 'id' in op):
                raise ValueError('Select a shape by exact name or id')
            hits = [s for s in slide.shapes if s.name==op.get('name',s.name)
                    and s.shape_id==op.get('id',s.shape_id)]
            if len(hits)!=1:
                raise ValueError(f"Page {op['page']}: missing or ambiguous shape")
            shape = hits[0]
            visible_pages.add(op['page'])
            if kind=='point':
                if not shape.has_chart:
                    raise ValueError('Expected a native chart')
                patch_point(shape,op,changes,counts)
                continue
            if kind=='bounds':
                x,y,w,h = op['bounds']
                if (not all(type(v) in (int,float) and math.isfinite(v) for v in (x,y,w,h))
                        or min(x,y)<0 or min(w,h)<=0 or x+w>prs.slide_width.pt or y+h>prs.slide_height.pt):
                    raise ValueError('Invalid bounds')
                shape.left,shape.top,shape.width,shape.height = map(Pt,(x,y,w,h))
            elif kind=='picture':
                patch_picture(slide,shape,op,base,changes,types)
            else:
                if kind=='cell' and shape.has_table:
                    cell = shape.table.cell(index1(op['row']),index1(op['column']))
                    if cell.is_spanned:
                        raise ValueError('Use the origin of a merged cell')
                    frame = cell.text_frame
                elif kind=='text' and shape.has_text_frame:
                    frame = shape.text_frame
                else:
                    raise ValueError('Unexpected shape type')
                replace_run(frame,op['old'],op['value'])
            changes[str(slide.part.partname).lstrip('/')] = slide.part.blob
        # Preserve all other pages, custom XML, notes, embedded files and masters.
        changed = {n:b for n,b in changes.items() if n not in archive.namelist() or archive.read(n)!=b}
        if not changed:
            raise ValueError('Plan made no changes')
        data = rebuild(archive,changed)
    structure = inspect(data)
    if not structure['ok']:
        raise ValueError(str(structure['errors']))
    reopened = Presentation(data)
    if len(prs.slides)!=len(reopened.slides) or sha(source)!=plan['source_sha256']:
        raise ValueError('Source changed during edit')
    report = dict(pages=sorted(pages),visible_pages=sorted(visible_pages),
                  parts=sorted(changed),source_sha256=plan['source_sha256'],
                  operations=len(plan['operations']),dry_run=output is None)
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('xb') as stream:
            stream.write(data.getbuffer())
        report.update(output_sha256=sha(output),visual_check=analyze(output))
    return report


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('pptx',type=Path)
    cli.add_argument('--plan',type=Path)
    cli.add_argument('--output',type=Path)
    cli.add_argument('--report',type=Path)
    args = cli.parse_args()
    try:
        if args.report and (args.report.exists() or args.report.suffix.lower()!='.json'):
            raise ValueError('Use a fresh JSON report path')
        if args.output and not args.plan:
            raise ValueError('Expected --plan')
        result = (edit(args.pptx,json.loads(args.plan.read_text('utf-8-sig')), args.plan.parent,args.output)
                  if args.plan else inventory(args.pptx))
        encoded = json.dumps(result,ensure_ascii=False,indent=2)
        if args.report:
            with args.report.open('x',encoding='utf8') as fp:
                fp.write(encoded+'\n')
        print(encoded)
    except (ValueError,TypeError,OSError,KeyError,AttributeError,IndexError,BadZipFile) as exc:
        cli.error(str(exc))
