"""Discover installed templates and build editable samples or selected page layouts."""
import argparse
import copy
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from native_renderer import build
from template_pack import inside, load_template

ROOT = Path(__file__).resolve().parents[1] / 'assets/templates'


def catalog(query=''):
    results = []
    query = query.strip().casefold()
    for entry in json.loads((ROOT/'catalog.json').read_text('utf8')):
        folder = inside(ROOT, entry['id'])
        template = load_template(folder/'template.json')
        if template['id'] != entry['id']:
            raise ValueError('Template id mismatch')
        preview = inside(folder, entry['preview'])
        tags = [entry['id'], entry['name'], *entry['tags']]
        matches = [tag for tag in tags if tag.casefold() in query]
        if query and not matches:
            continue
        results.append(dict(entry, version=template['version'], layouts=list(template['layouts']),
                            matches=matches, preview=str(preview), template=str(folder/'template.json')))
    # An explicitly named template takes precedence over broad topical tags.
    def rank(row):
        explicit = row['id'].casefold() in query or row['name'].casefold() in query
        return explicit,sum(len(t) for t in row['matches'])
    return sorted(results,key=rank,reverse=True)


def customize(scene, plan, root, base):
    if set(plan)-{'title','pages'} or not isinstance(plan.get('pages'), list) or not plan['pages']:
        raise ValueError('Plan needs pages and optional title')
    layouts = {p['layout']:p for p in scene['pages']}
    selected = []
    for number, item in enumerate(plan['pages'], 1):
        if set(item)-{'layout','text','images','tables','charts','notes'}:
            raise ValueError(f'Unknown plan fields on page {number}')
        page = copy.deepcopy(layouts[item['layout']])
        page['id'] = number
        if 'notes' in item:
            page['notes'] = item['notes']
        objects = {e['elementId']:e for e in page['elements']}
        if '页号' in objects:
            objects['页号']['content']['text'] = f"{number:02} / {len(plan['pages']):02}"
        for key, value in item.get('text', {}).items():
            if objects[key]['elementType'] != 'text' or not isinstance(value, str):
                raise ValueError(f'{key}: expected a text object and a string')
            objects[key]['content']['text'] = value
        for key, rows in item.get('tables', {}).items():
            cells = objects[key]['rows']
            if len(cells)!=len(rows) or any(len(a)!=len(b) for a,b in zip(cells, rows)):
                raise ValueError(f'{key}: table dimensions changed')
            for line, values in zip(cells, rows):
                for cell, value in zip(line, values):
                    cell['text'] = str(value)
        for key, chart in item.get('charts', {}).items():
            objects[key]['data']['rows'] = chart['rows']
            objects[key]['dataSource'] = chart['dataSource']
        for index, (key, spec) in enumerate(item.get('images', {}).items(), 1):
            slot = objects[key]
            if not (slot.get('picturePlaceholder') or slot['elementType']=='image') or set(spec)-{'file','fit','anchor'}:
                raise ValueError(f'{key}: select an image or photo placeholder with file and optional fit')
            source = inside(base, spec['file'])
            if source.suffix.lower() not in ('.png','.jpg','.jpeg'):
                raise ValueError('Photo must be PNG or JPEG')
            dest = f'media/input-{number:02}-{index:02}{source.suffix.lower()}'
            if (root/dest).exists():
                raise ValueError(f'Image name collision: {dest}')
            (root/'media').mkdir(exist_ok=True)
            shutil.copy2(source, root/dest)
            replacement = {k:slot[k] for k in ['elementId','bounds','rotation'] if k in slot}
            fit = {'mode':spec.get('fit',slot.get('fit',{}).get('mode','contain'))}
            if 'anchor' in spec:
                fit['anchor'] = spec['anchor']
            elif fit['mode']=='cover' and 'anchor' in slot.get('fit',{}):
                fit['anchor'] = slot['fit']['anchor']
            replacement.update(elementType='image',src=dest,fit=fit,
                               raster_reason='用户选定的原始图像，可独立替换')
            slot.clear()
            slot.update(replacement)
        selected.append(page)
    return dict(scene, pages=selected, title=plan.get('title',scene['title']))


def inherited_content(source, scene):
    """List unchanged sample content, including partial tables and chart data."""
    layouts = {p['layout']:p for p in source['pages']}
    findings = []
    for page in scene['pages']:
        sample = layouts[page['layout']]
        original = {e['elementId']:e for e in sample['elements']}
        items = []
        if page.get('notes') and page['notes'] == sample.get('notes'):
            items.append(dict(kind='notes'))
        for e in page['elements']:
            key, kind = e['elementId'], e['elementType']
            old = original[key]
            if key == '页号':
                continue
            item = dict(kind=kind,object=key)
            if e.get('picturePlaceholder'):
                item['kind'] = 'empty_photo_slot'
            elif kind == 'text':
                text = e['content'].get('text','').strip()
                if not text or text != old['content'].get('text','').strip():
                    continue
                item['text'] = text
            elif kind == 'image':
                if e['src'] != old.get('src'):
                    continue
                item['file'] = e['src']
            elif kind in ('table','chart'):
                def cells(obj):
                    if kind == 'chart':
                        return obj['data']['rows']
                    return [[cell.get('text','') for cell in row] for row in obj['rows']]
                keep = [f'R{i}C{j}' for i,(a,b) in enumerate(zip(cells(e),cells(old)),1)
                        for j,(v,w) in enumerate(zip(a,b),1) if v == w and str(v).strip()]
                if not keep:
                    continue
                item['unchanged_cells'] = keep
            else:
                continue
            items.append(item)
        if items:
            findings.append(dict(page=page['id'],layout=page['layout'],items=items))
    return dict(title_inherited=scene['title']==source['title'],pages=findings,
                scope='Unchanged sample values and empty photo slots. Review labels and intentional reuse manually.')


def make(template_id, output, plan_path=None, portable=False):
    entry = next((e for e in catalog() if e['id']==template_id), None)
    if not entry:
        raise ValueError('Unknown template')
    if output.exists():
        raise ValueError('Choose a fresh output directory')
    with TemporaryDirectory(prefix='slides-library-') as workspace:
        root = Path(workspace)
        template_dir = Path(entry['template']).parent
        sample_scene = template_dir/'scene.json'
        if sample_scene.is_file():
            (root/'template').mkdir()
            shutil.copy2(template_dir/'template.json', root/'template/template.json')
        else:
            shutil.copytree(template_dir, root/'template')
        theme = load_template(root/'template/template.json')
        assets = theme['resources'].get('images', {}).copy()
        if theme['resources'].get('background'):
            assets['body-backdrop'] = theme['resources']['background']
        for path in assets.values():
            target = inside(root, path)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(inside(template_dir, path), target)
        if sample_scene.is_file():
            scene = json.loads(sample_scene.read_text('utf-8-sig'))
            for page in scene['pages']:
                for obj in page['elements']:
                    if obj['elementType'] == 'image':
                        asset = inside(template_dir, obj['src'])
                        dest = inside(root, obj['src'])
                        dest.parent.mkdir(exist_ok=True, parents=True)
                        shutil.copy2(asset, dest)
        elif template_id == 'engineering-defense':
            from engineering_sample import create_scene
            scene = create_scene(theme)
        elif template_id == 'qiheng-pixel':
            from build_qiheng_sample import create_scene
            scene = create_scene(theme, assets, portable)
        elif template_id == 'fieldwork-scrapbook':
            from build_scrapbook_sample import create_scene
            scene = create_scene(theme, assets['body-backdrop'], assets['cover-landscape'])
        else:
            raise ValueError('No builder registered')
        if plan_path:
            source = scene
            scene = customize(scene, json.loads(plan_path.read_text('utf-8-sig')), root, plan_path.parent)
        (root/'scene.json').write_text(json.dumps(scene, ensure_ascii=False, indent=2), encoding='utf8')
        deck = build(root/'scene.json', output)
        if plan_path:
            review = inherited_content(source,scene)
            (output/'sample-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        return deck


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    subs = cli.add_subparsers(dest='command', required=True)
    show = subs.add_parser('list')
    show.add_argument('--query', default='')
    generate = subs.add_parser('build')
    generate.add_argument('template_id')
    generate.add_argument('--output-dir', required=True, type=Path)
    generate.add_argument('--portable-fonts', action='store_true')
    generate.add_argument('--plan', type=Path)
    args = cli.parse_args()
    try:
        if args.command == 'list':
            print(json.dumps(catalog(args.query), ensure_ascii=False, indent=2))
        else:
            print(make(args.template_id, args.output_dir, args.plan, args.portable_fonts))
            if args.plan:
                print('Review inherited sample content:',args.output_dir/'sample-review.json')
    except (ValueError, OSError, KeyError, TypeError) as exc:
        cli.error(str(exc))
