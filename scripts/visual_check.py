"""Find likely layout problems. A clean report still requires visual inspection."""
import argparse
import hashlib
import json
from collections import Counter
from itertools import combinations
from pathlib import Path
import math
import re

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.dml import MSO_COLOR_TYPE
from PIL import Image


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bounds(shape):
    values = (shape.left, shape.top, shape.width, shape.height)
    if any(v is None for v in values):
        return None
    x,y,w,h = [v.pt for v in values]
    angle = math.radians(shape.rotation)
    sin, cos = abs(math.sin(angle)), abs(math.cos(angle))
    rw, rh = w*cos + h*sin, h*cos + w*sin
    return x+(w-rw)/2, y+(h-rh)/2, rw, rh


def overlap(a, b):
    x,y,w,h = a
    l,t,u,v = b
    area = min(w*h, u*v)
    if area <= 0:
        return 0
    return max(0,min(x+w,l+u)-max(x,l))*max(0,min(y+h,t+v)-max(y,t))/area


def contrast_hint(pixels, size, metric, runs):
    """Approximate local contrast, never an accessibility compliance judgment."""
    if pixels is None or not metric or 'text_left' not in metric or not runs:
        return None
    # Theme colors and rich text cannot be resolved reliably from a single run.
    colors = {r.font.color.rgb for r in runs if r.font.color.type == MSO_COLOR_TYPE.RGB}
    if len(colors)!=1 or any(r.font.color.type != MSO_COLOR_TYPE.RGB for r in runs):
        return None
    sx,sy = pixels.width/size[0], pixels.height/size[1]
    x,y = metric['text_left']*sx,metric['text_top']*sy
    w,h = metric['text_width']*sx,metric['text_height']*sy
    if w<5 or h<5:
        return None
    def lum(color):
        values = [v/255 for v in color]
        linear = [v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in values]
        return sum(a*b for a,b in zip(linear,(.2126,.7152,.0722)))

    # Sample a grid across the rendered text envelope, using median luminance
    # to reduce the influence of glyphs. Includes imagery behind the text.
    xs = [int(x+w*(i+.5)/19) for i in range(19)]
    ys = [int(y+h*(j+.5)/9) for j in range(9)]
    def sample(points):
        return [pixels.getpixel((u,v)) for u,v in points
                if 0<=u<pixels.width and 0<=v<pixels.height]

    samples = sample((u,v) for u in xs for v in ys)
    if len(samples)<85:
        return None
    # Dense, bold glyphs can cover most grid intersections. Trust the margin
    # only if its flat color is also the most common color inside the text.
    edge = sample([(u,v) for u in xs for v in (int(y)-2,int(y+h)+2)] +
                  [(u,v) for u in (int(x)-2,int(x+w)+2) for v in ys])
    color, hits = Counter(samples).most_common(1)[0]
    if len(edge)>=28 and edge.count(color)>=.8*len(edge) and hits>=.25*len(samples):
        paper = lum(color)
    else:
        paper = sorted(map(lum,samples))[len(samples)//2]
    ink = lum(colors.pop())
    return (max(paper,ink)+.05)/(min(paper,ink)+.05)


def evidence_position(slide,width,height):
    """Find a dominant side-by-side chart, image or table, ignoring backdrops."""
    boxes = [bounds(s) for s in slide.shapes if s.has_chart or s.has_table or
             s.shape_type == MSO_SHAPE_TYPE.PICTURE]
    candidates = [b for b in boxes if b and b[2]*b[3] >= width*height*.18 and b[2]<=width*.70]
    if len(candidates)!=1:
        return None
    x,_,w,_ = candidates[0]
    center = (x+w/2)/width
    return 'left' if center<.42 else 'right' if center>.58 else None


def analyze(pptx, rendered=None):
    pptx = Path(pptx)
    slides = Presentation(pptx)
    width, height = slides.slide_width.pt, slides.slide_height.pt
    results, errors = [], []
    manifest = {}
    actual_hash = sha(pptx)
    if rendered:
        rendered = Path(rendered)
        if (rendered/'render-report.json').is_file():
            manifest = json.loads((rendered/'render-report.json').read_text('utf-8-sig'))
            if manifest.get('pptx_sha256', actual_hash) != actual_hash:
                errors.append('Render report belongs to another PPTX')
            if [s.get('index') for s in manifest['slides']] != list(range(1,len(slides.slides)+1)):
                errors.append('Render report page count or index mismatch')
        if {p.name for p in rendered.glob('*.png')} != {f'{i+1:02}.png' for i in range(len(slides.slides))}:
            errors.append('Expected one numbered PNG per slide')
    by_page = {v['index']:v for v in manifest.get('slides', [])}
    bound = bool(manifest.get('pptx_sha256')) and all(s.get('png_sha256') for s in by_page.values())
    if manifest.get('pptx_sha256') and not bound:
        errors.append('Render report missing PNG hashes')
    titles = {}
    last_side, streak = None, 0
    for index, slide in enumerate(slides.slides,1):
        flags, objects = [], []
        metrics = by_page.get(index,{})
        text_info = {m['shape']:m for m in metrics.get('text_metrics',[])}
        pixels = None
        side = evidence_position(slide,width,height)
        streak = streak+1 if side and side==last_side else int(bool(side))
        last_side = side
        summary = dict(page=index, issues=flags, evidence_side=side)
        results.append(summary)

        def flag(code, name, **detail):
            flags.append(dict(code=code, object=name, **detail))

        if streak==3:
            flag('repeated_placement','layout',side=side,pages=[index-2,index-1,index])
        if rendered:
            path = rendered/f'{index:02}.png'
            if not path.is_file():
                errors.append(f'Page {index}: missing render')
            else:
                summary['png_sha256'] = sha(path)
                if metrics.get('png_sha256', summary['png_sha256']) != summary['png_sha256']:
                    errors.append(f'Page {index}: PNG changed since export')
                with Image.open(path) as im:
                    if im.format != 'PNG' or abs(im.height - im.width*height/width) > 1:
                        errors.append(f'Page {index}: wrong image format or aspect ratio')
                    pixels = im.convert('RGB')
                    if all(lo == hi for lo,hi in pixels.getextrema()):
                        flag('blank_render',path.name)
        for m in metrics.get('overflow_candidates',[]):
            flag('text_overflow',m['shape'],size=[m['text_width'],m['text_height']],box=m['bounds'])
        for name, info in text_info.items():
            if info['lines']>1 and info['last_line_chars']==1:
                flag('single_character_line',name)
        for s in slide.shapes:
            rect = bounds(s)
            if not rect:
                flag('unknown_geometry',s.name)
                continue
            x,y,w,h = rect
            if x < -1 or y < -1 or x+w>width+1 or y+h>height+1:
                flag('off_canvas',s.name,bounds=[round(v,1) for v in rect])
            if s.has_text_frame and s.text.strip():
                objects.append((s.name,rect))
                runs = [run for p in s.text_frame.paragraphs for run in p.runs if run.text.strip()]
                sizes = [r.font.size.pt for r in runs if r.font.size is not None]
                metric = text_info.get(s.name)
                if bound and not errors and not s.rotation:
                    ratio = contrast_hint(pixels,(width,height),metric,runs)
                    if ratio is not None and ratio<2.6:
                        flag('low_local_contrast',s.name,estimated_ratio=round(ratio,2))
                if sizes and min(sizes)<11:
                    flag('small_text',s.name,points=min(sizes))
                if re.search(r'主标题|^标题$|^title(?:\s|$)', s.name, re.I) and sizes:
                    info = text_info.get(s.name,{})
                    summary['title'] = dict(name=s.name,points=max(sizes),font=runs[0].font.name,
                        bold=runs[0].font.bold,lines=info.get('lines'),
                        width_fraction=round(info['text_width']/width,3) if 'text_width' in info else None)
                    if index > 1:
                        titles.setdefault(s.name,[]).append((index,summary['title']))
            elif s.has_table or s.has_chart:
                objects.append((s.name,rect))
            elif s.shape_type==MSO_SHAPE_TYPE.PICTURE:
                fraction = (1-s.crop_left-s.crop_right)*(1-s.crop_top-s.crop_bottom)
                if fraction < .55:
                    flag('heavy_crop',s.name,visible_fraction=round(fraction,3))
            elif s.shape_type==MSO_SHAPE_TYPE.GROUP:
                flag('review_group',s.name)
        for (a,ra),(b,rb) in combinations(objects,2):
            fraction = overlap(ra,rb)
            if fraction>.12:
                flag('content_overlap',a,other=b,fraction=round(fraction,3))
    for name, group in titles.items():
        if len(group)<3:
            continue
        signatures = [(v['font'],v['points'],v['bold']) for _,v in group]
        majority = max(signatures,key=signatures.count)
        for (i, _), signature in zip(group,signatures):
            if signature != majority and signatures.count(majority)>len(group)/2:
                results[i-1]['issues'].append(dict(code='title_style_change',object=name,expected=majority))
    warnings = [p['page'] for p in results if p['issues']]
    return dict(ok=not errors,errors=errors,pptx_sha256=actual_hash,review_pages=warnings,pages=results,
                render_binding='hash' if bound and not errors else 'unverified',
                scope='Structural hints and available renderer metrics. Review all renders visually.')


def compare_renders(report, rendered, baseline, edit_report=None):
    """Compare actual slides. Enforce the authorized page set only for a bound edit."""
    if not rendered or not baseline:
        raise ValueError('Comparison requires --rendered and --baseline')
    count = len(report['pages'])
    expected = {f'{n:02}.png' for n in range(1,count+1)}

    def load(folder):
        folder = Path(folder)
        manifest = json.loads((folder/'render-report.json').read_text('utf-8-sig'))
        if not re.fullmatch(r'[a-f0-9]{64}',manifest.get('pptx_sha256','')):
            raise ValueError('Missing or invalid presentation hash')
        if {p.name for p in folder.glob('*.png')} != expected:
            raise ValueError('Render page sets differ')
        if [s.get('index') for s in manifest['slides']] != list(range(1,count+1)):
            raise ValueError('Invalid render index sequence')
        for page in manifest['slides']:
            path = folder/f"{page['index']:02}.png"
            if page.get('file') != path.name or sha(path) != page.get('png_sha256'):
                raise ValueError(f'Unbound or changed render: {path.name}')
            with Image.open(path) as im:
                if im.size != (manifest['width'],manifest['height']):
                    raise ValueError('Render size differs from report')
        return manifest

    old, new = load(baseline), load(rendered)
    if new['pptx_sha256'] != report['pptx_sha256']:
        raise ValueError('Rendered file does not match analyzed PPTX')
    if any(old[k] != new[k] for k in ('width','height','renderer','version')):
        raise ValueError('Compare at the same resolution and renderer version')
    allowed = None
    if edit_report is not None:
        if (edit_report.get('dry_run') is not False or
                edit_report.get('source_sha256') != old['pptx_sha256'] or
                edit_report.get('output_sha256') != new['pptx_sha256']):
            raise ValueError('Edit report does not match both render reports')
        pages = edit_report.get('visible_pages',edit_report['pages'])
        if any(type(i) is not int or not 1 <= i <= count or i not in edit_report['pages'] for i in pages):
            raise ValueError('Invalid expected page list')
        allowed = set(pages)

    changed, unexpected = [], []
    for item, a, b in zip(report['pages'],old['slides'],new['slides']):
        i = item['page']
        if a['png_sha256'] != b['png_sha256']:
            changed.append(i)
            if allowed is not None and i not in allowed:
                unexpected.append(i)
                item['issues'].append(dict(code='unexpected_page_change'))
        if allowed is not None and i in allowed:
            continue
        # Text metrics can change even when both versions fit their text boxes.
        before = {r['shape']:r for r in a.get('text_metrics',[])}
        for r in b.get('text_metrics',[]):
            prev = before.get(r['shape'])
            if not prev:
                continue
            fields = ('text_width','text_height')
            if prev['lines'] != r['lines'] or any(abs(prev[k]-r[k]) > max(2,prev[k]*.05) for k in fields):
                item['issues'].append(dict(code='text_metrics_changed',object=r['shape'],
                    before=[round(prev[k],2) for k in fields]+[prev['lines']],
                    after=[round(r[k],2) for k in fields]+[r['lines']]))
    if unexpected:
        report['errors'].append(f'Unexpected rendered changes on pages {unexpected}')
    report['comparison'] = dict(source_sha256=old['pptx_sha256'],changed_pages=changed,
        expected_pages=sorted(allowed) if allowed is not None else None, unexpected_pages=unexpected)
    report['review_pages'] = sorted(set(changed) | {p['page'] for p in report['pages'] if p['issues']})
    report['ok'] = not report['errors']
    return report


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('pptx',type=Path)
    cli.add_argument('--rendered',type=Path)
    cli.add_argument('--output',type=Path)
    cli.add_argument('--baseline',type=Path,help='Previously exported PNGs and render-report.json')
    cli.add_argument('--edit-report',type=Path,help='Check which pages a local edit could change')
    args = cli.parse_args()
    if args.edit_report and not args.baseline:
        cli.error('--edit-report requires --baseline and --rendered')
    report = analyze(args.pptx,args.rendered)
    if args.baseline:
        try:
            plan = json.loads(args.edit_report.read_text('utf-8-sig')) if args.edit_report else None
            compare_renders(report,args.rendered,args.baseline,plan)
        except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc:
            cli.error(str(exc))
    data = json.dumps(report,ensure_ascii=False,indent=2)
    if args.output:
        with args.output.open('x',encoding='utf8') as fp:
            fp.write(data+'\n')
    print(data)
    raise SystemExit(0 if report['ok'] else 1)
