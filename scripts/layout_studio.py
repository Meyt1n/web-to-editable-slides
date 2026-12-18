"""Compose editable pages from a small brief, or render alternative arrangements."""
import argparse
import json
import math
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unicodedata

from native_renderer import build
from template_pack import inside

SANS = 'Microsoft YaHei'
SERIF = 'STZhongsong'
NUM = 'Arial'
MONO = 'Consolas'
COLORS = dict(ink='#142E3F', muted='#405B67', paper='#FAF6ED', line='#BDCCC8',
              coral='#BD4226', fire='#FF7950', gold='#FFBE65', jade='#76C5BF',
              ochre='#905C18', violet='#634979', green='#216D6C', light='#D4E5DE', white='#FFFFFF')


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf8')


def units(text):
    return max(sum(1 if unicodedata.east_asian_width(c) in 'WF' else .58 for c in line)
               for line in text.split('\n'))


def checked_text(s, field, maximum=60):
    if not isinstance(s,str) or not s.strip() or not s.isprintable() or units(s)>maximum:
        raise ValueError(f'{field}: expected a short, nonempty single line (up to {maximum} CJK units)')
    return s


def percent(count, total):
    if count==0 or count==total:
        return '0%' if count==0 else '100%'
    value = round(100*count/total,1)
    if value==0:
        return '<0.1%'
    if value==100:
        return '>99.9%'
    return f'{value:g}%'


class Page:
    def __init__(self, layout, notes, bg='paper', colors=None):
        self.colors = dict(COLORS,**(colors or {}))
        self.elements = []
        self.data = dict(layout=layout,pageType=layout,elements=self.elements,
                         background=self.fill(bg),notes=notes)

    def fill(self, color):
        return dict(type='solid',color=self.colors[color])

    def add(self, key, kind, box, **cfg):
        self.elements.append(dict(elementId=key,elementType=kind,
                                  bounds=[round(x,4) for x in box],**cfg))

    def text(self,key,value,box,sz,color='ink',font=SANS,bold=False,align='left',line=1.08):
        style = dict(text=value,fontFamily=font,fontSize=sz,color=self.colors[color],
                     bold=bold,align=[align,'middle'],lineHeight=line,wrap=False)
        self.add(key,'text',box,content=style)

    def block(self,key,box,color,shape='rect'):
        self.add(key,'shape',box,shapeName=shape,fill=self.fill(color))

    def path(self,key,box,path,color,view=(100,100)):
        self.add(key,'shape',box,shapeName='custom',viewBox=list(view),path=path,fill=self.fill(color))

    def caption(self,source,dark=False):
        self.text('来源',source,[43,487,790,29],12,'light' if dark else 'muted')
        self.text('页号','',[840,485,78,31],13,'light' if dark else 'muted',MONO,False,'right')

    def header(self,kicker,title,dark=False):
        self.block('小标',[44,35,13,13],'fire' if dark else 'coral')
        self.text('栏目',kicker,[70,25,826,31],14,'light' if dark else 'muted',SANS,True)
        self.text('主标题',title,[40,62,880,66],min(36,int(850/max(units(title),1))),
                  'paper' if dark else 'ink',SANS,True)


def counts(spec):
    a,b = spec['value'],spec['total']
    if type(a)!=int or type(b)!=int or not 0<=a<=b or not 1<=b<=999999999:
        raise ValueError('Expected integer counts with 0 <= value <= total and 1 <= total <= 999999999')
    return a,b


def choice(spec,explore=False):
    """Do not quietly sample a large population or draw sub-pixel quantities."""
    kind = spec['kind']
    if kind=='share':
        a,b = counts(spec)
        options = []
        if b<=120 and 0<a<b:
            options.append('units')
        if 0<a<b and min(a,b-a)*872/b>=2:
            options.append('split')
        options.append('ratio')
    elif kind=='flow':
        options = ['ribbons']
    elif kind=='photo':
        options = ['plate','spread']
    else:
        raise ValueError(f'Unknown relationship {kind}')
    layout = spec.get('layout','auto')
    if layout!='auto' and layout not in options:
        raise ValueError(f'{layout} cannot represent this input. Choose one of {options}')
    if explore:
        return options
    return [options[0] if layout=='auto' else layout]


def grid_size(num, den):
    """Favor filled rows and a clear break between the two groups."""
    def penalty(cols):
        rows = math.ceil(den/cols)
        blank = (rows*cols-den)/den
        return (abs(math.log(cols/rows/1.8)) + 2*blank
                + .22*bool(num%rows) + .19*bool(den%cols))
    cols = min(range(1,min(den,16)+1),key=penalty)
    return cols,math.ceil(den/cols)


def share(s, layout):
    num,den = counts(s)
    pct, unit = percent(num,den), checked_text(s['unit'],'unit',3)
    part = checked_text(s['part'],'part',10)
    whole = checked_text(s['whole'],'whole',10)
    rest = checked_text(s.get('rest','其他'),'rest',10)
    dark = layout=='ratio'
    p = Page(layout,s['notes'],'ink' if dark else 'paper')
    p.header(s['section'],s['title'],dark)
    p.caption(s['source'],dark)
    t = p.text
    if layout=='units':
        # Each object represents exactly one item. Leave the final column incomplete when needed.
        cols,rows = grid_size(num,den)
        pitch = min(54,490/cols,260/rows)
        x0,y0 = 289-pitch*cols/2,276-pitch*rows/2
        d = pitch*.72
        for i in range(den):
            x,y = x0+(i//rows+.14)*pitch,y0+(i%rows+.14)*pitch
            p.block(f'计数{i+1}',[x,y,d,d],'coral' if i<num else 'line','ellipse')
        t('读图',f'每个圆代表 1 {unit}，共 {den:,} {unit}',[48,420,480,35],15,'muted',align='center')
        t('占比',pct,[570,145,351,120],min(94,525//len(pct)),'coral',NUM,True)
        t('分母',f'{whole}  {den:,} {unit}',[576,264,345,40],17,'ink',SANS,True)
        p.block('刻线',[577,321,334,1],'line')
        for j,(label,val,color) in enumerate([(part,num,'coral'),(rest,den-num,'line')]):
            y = 337+51*j
            p.block(f'图例{j}',[578,y+12,13,13],color,'ellipse')
            t(f'类别{j}',label,[603,y,183,36],16)
            t(f'计数值{j}',f'{val:,} {unit}',[791,y,120,36],16,align='right',bold=True)
    elif layout=='split':
        w = 872*num/den
        t('分母',f'{whole}  /  {den:,} {unit}',[43,149,665,36],17,'muted')
        t('占比',pct,[710,127,207,66],42,'coral',NUM,True,'right')
        p.block('部分',[44,207,w,94],'coral')
        p.block('余量',[44+w,207,872-w,94],'light')
        for j,(label,val,x,c) in enumerate([(part,num,44,'coral'),(rest,den-num,505,'green')]):
            p.block('色键'+str(j),[x,347,19,19],'coral' if not j else 'light')
            t('类别'+str(j),label,[x+34,336,363,40],18,'ink',bold=True)
            t('件数'+str(j),f'{val:,} {unit}',[x+31,382,375,68],37 if val<100000 else 30,c,SANS,True)
    else:
        t('占比',pct,[38,155,537,189],min(150,820//len(pct)),'fire',NUM,True)
        t('分子',part,[47,354,469,65],32,'paper',bold=True)
        for j,(label,val) in enumerate([(part,num),(whole,den)]):
            y = 160+141*j
            t('项目'+str(j),label,[604,y,311,38],16,'light',align='center')
            t('件数'+str(j),f'{val:,} {unit}',[596,y+38,327,70],35 if val<100000 else 25,
              'paper',bold=True,align='center')
        p.block('除线',[612,285,296,2],'fire')
    return p


def flow(s):
    num,den = counts(s)
    rows = s['parts']
    if (not isinstance(rows,list) or not 2<=len(rows)<=5 or not 0<num<=den or
            any(not isinstance(row,list) or len(row)!=2 or type(row[1])!=int or row[1]<=0 for row in rows)
            or sum(row[1] for row in rows)!=num):
        raise ValueError('Use 2–5 positive counts adding to value')
    labels = [checked_text(r[0],'category',8) for r in rows]
    if len(set(labels))!=len(labels):
        raise ValueError('Duplicate category')
    unit = checked_text(s['unit'],'unit',3)
    part = checked_text(s['part'],'part',11)
    if min(v for _,v in rows)*184/num<1:
        raise ValueError('A ribbon would be smaller than 1 pt. Use a table or group small categories.')
    p = Page('ribbons',s['notes'])
    p.header(s['section'],s['title'])
    p.caption(s['source'])
    p.text('分组',part,[43,146,221,41],18,'ink',bold=True)
    p.text('件数',f'{num:,}',[38,192,218,100],min(78,345//len(f'{num:,}')),'ink',NUM,True)
    p.text('单位',f'单位  /  {unit}',[44,296,207,31],14,'muted')
    p.block('口径线',[44,351,166,1],'line')
    whole = checked_text(s['whole'],'whole',10)
    p.text('分母',f'{whole}\n{den:,} {unit}',[44,362,225,73],16,'muted',line=1.24)
    # Preserve total thickness at both ends. Gaps are only applied to the outlets.
    heights = [184*v/num for _,v in rows]
    # Reserve space for the labels even for four tiny consecutive branches.
    gaps = [max(0,40-(a+b)/2) for a,b in zip(heights,heights[1:])]
    extra = (124-sum(gaps))/len(gaps)
    start,offset = 204,0
    # Preserve input order and keep the largest branch visually prominent.
    rank = sorted(range(len(rows)),key=lambda i:-rows[i][1])
    for i,(label,value) in enumerate(rows):
        dy,h = sum(gaps[:i])+i*extra-62,heights[i]
        y0,y1 = start+offset,start+offset+dy
        y = min(y0,y1)
        a,b = y0-y,y1-y
        path = (f'M 0 {a} C 171 {a} 198 {b} 374 {b} L 374 {b+h} '
                f'C 198 {b+h} 171 {a+h} 0 {a+h} Z')
        color = ['coral','green','muted','violet','ochre'][rank.index(i)]
        p.path('分流'+label,[264,y,374,h+abs(dy)],path,color,(374,h+abs(dy)))
        p.block('末端'+label,[638,y1,7,h],color)
        cy = y1+h/2
        p.text('类别'+str(i),label,[664,cy-18,134,36],16,'ink',bold=True)
        value_text = f'{value:,}'
        p.text('数量'+str(i),value_text,[803,cy-19,114,38],min(24,172//len(value_text)),
               'coral' if i==rank[0] else 'ink',NUM,True,'right')
        offset += h
    return p


def photo(s,layout,root,base):
    """Alternate full-height and panoramic crops of the same independent asset."""
    from PIL import Image
    import hashlib
    anchor = s.get('anchor',[.5,.5])
    if (not isinstance(anchor,list) or len(anchor)!=2 or
            any(type(a) not in (int,float) or not 0<=a<=1 for a in anchor)):
        raise ValueError('anchor requires two numbers in [0,1]')
    file = inside(base,s['file'])
    with Image.open(file) as im:
        if im.format not in ('JPEG','PNG'):
            raise ValueError('Use a PNG or JPEG photo')
        suffix = 'jpg' if im.format=='JPEG' else 'png'
        if layout=='auto':
            # Cover cropping retains the most area at the closest aspect ratio.
            layout = 'plate' if im.width/im.height < math.sqrt((642/540)*(960/329)) else 'spread'
        im.verify()
    digest = hashlib.sha256(file.read_bytes()).hexdigest()
    dst = 'media/'+digest[:16]+'.'+suffix
    (root/'media').mkdir(exist_ok=True)
    shutil.copyfile(file,root/dst)
    p = Page(layout,s['notes'])
    title = checked_text(s['title'],'photo title',10)
    lines = s['lines']
    if not isinstance(lines,list) or not 1<=len(lines)<=3:
        raise ValueError('Use one to three caption lines')
    caption = '\n'.join(checked_text(x,'caption',19) for x in lines)
    portrait = layout=='plate'
    p.add('主图','image',[318,0,642,540] if portrait else [0,0,960,329],
          src=dst,fit=dict(mode='cover',anchor=anchor),
          raster_reason=s['source'])
    if portrait:
        p.text('栏目',s['section'],[42,39,252,30],14,'coral',bold=True)
        p.text('主标题',title,[42,102,56,352],min(43,252//len(title)),'ink',SERIF,False,'center')
        p.elements[-1]['content']['direction']='vertical'
        for i,phrase in enumerate(lines):
            p.text('注释'+str(i),phrase,[244-34*i,106,28,340],13,'muted',SERIF,False,'left')
            p.elements[-1]['content']['direction']='vertical'
        p.text('来源',s['source'],[42,468,250,40],12,'muted')
    else:
        p.text('栏目',s['section'],[42,353,409,32],15,'coral',bold=True)
        p.text('主标题',title,[39,390,437,67],36,'ink',SERIF)
        p.text('图注',caption,[511,351,411,103],17,'muted',line=1.27)
        p.caption(s['source'])
    return p


def create(spec,root,base,explore=False):
    if not isinstance(spec,dict) or set(spec)!={'title','pages'} or not isinstance(spec['pages'],list) or not spec['pages']:
        raise ValueError('Provide a title and a nonempty pages list')
    checked_text(spec['title'],'deck title')
    pages,log = [],[]
    for i,s in enumerate(spec['pages'],1):
        if not isinstance(s,dict) or s.get('kind') not in ('share','flow','photo'):
            raise ValueError(f'Expected share, flow or photo on page {i}')
        checked_text(s['section'],'section',14 if s['kind']=='photo' else 46)
        checked_text(s['title'],'title',31)
        checked_text(s['source'],'source',18 if s['kind']=='photo' else 56)
        checked_text(s['notes'],'notes',500)
        allowed = {'kind','section','title','source','notes','layout'}
        allowed.update({'photo':{'file','anchor','lines'},'flow':{'value','total','unit','whole','part','parts'},
                        'share':{'value','total','unit','whole','part','rest'}}[s['kind']])
        if set(s)-allowed:
            raise ValueError(f'Unexpected fields on page {i}: {sorted(set(s)-allowed)}')
        for layout in choice(s,explore):
            if s['kind']=='photo':
                if not explore and s.get('layout','auto')=='auto':
                    layout = 'auto'
                page = photo(s,layout,root,base)
                layout = page.data['layout']
            elif s['kind']=='flow':
                page = flow(s)
            else:
                page = share(s,layout)
            pages.append(page)
            log.append(dict(input_page=i,page=len(pages),layout=layout))
    return pages,log


def render(pages, title, root, output):
    layouts = {}
    for i,p in enumerate(pages,1):
        p.data['id'] = i
        slots = {}
        for obj in p.elements:
            if obj['elementId']=='页号':
                obj['content']['text'] = f'{i:02} / {len(pages):02}'
            if obj['elementType']!='shape':
                slots[obj['elementId']] = obj['bounds']
        key = p.data['layout']
        if key in layouts and layouts[key]['slots']!=slots:
            key = p.data['layout'] = f'{key}-{i}'
        layouts[key] = dict(slots=slots)
    template = dict(schema_version='1.0',origin='native',id='layout-studio',title=title,version='1.0',
        canvas=[960,540],palette={k:v for p in pages for k,v in p.colors.items()},
        resources=dict(fonts={k:{'system_font':True} for k in [SANS,SERIF,NUM,MONO]}),
        typography=dict(heading=dict(family=SANS,size=36),body=dict(family=SANS,size=17)),
        components=dict(margin=dict(x=44)),references=[],layouts=layouts)
    (root/'template').mkdir()
    write(root/'template/template.json',template)
    write(root/'scene.json',dict(version=1,title=title,size=[960,540],template_file='template/template.json',
                                pages=[p.data for p in pages]))
    return build(root/'scene.json',output)


def select(spec,picks):
    """Resolve one page per input, using the exact order of the exploration."""
    if not isinstance(spec,dict) or not isinstance(spec.get('pages'),list):
        raise ValueError('Expected a pages list')
    if len(picks)!=len(spec['pages']):
        raise ValueError('Select exactly one alternative for each input page, in input order')
    first = 1
    for pos,(s,number) in enumerate(zip(spec['pages'],picks),1):
        if not isinstance(s,dict):
            raise ValueError(f'Expected an object on page {pos}')
        layouts = choice(s,True)
        last = first+len(layouts)-1
        if type(number)!=int or not first<=number<=last:
            raise ValueError(f'Input page {pos} needs a candidate in [{first}, {last}]')
        s['layout'] = layouts[number-first]
        first = last+1


def compose(source,output,explore=False,picks=None):
    source = Path(source)
    spec = json.loads(source.read_text('utf-8-sig'))
    if picks is not None:
        if explore:
            raise ValueError('Use either explore or picks')
        select(spec,picks)
    with TemporaryDirectory() as folder:
        root = Path(folder)
        pages,log = create(spec,root,source.parent,explore)
        deck = render(pages,spec['title'],root,Path(output))
        # The archived brief must still work after moving the project.
        for entry,page in zip(log,pages):
            for obj in page.elements:
                if obj['elementType']=='image':
                    spec['pages'][entry['input_page']-1]['file'] = obj['src']
        write(deck.parent/'brief.json',spec)
        write(deck.parent/'variants.json',dict(explore=explore,pages=log))
        return deck


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('brief',type=Path)
    cli.add_argument('--output-dir',required=True,type=Path)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--explore',action='store_true',help='Generate applicable alternatives for comparison')
    mode.add_argument('--pick',type=int,nargs='+',help='Pick one candidate number per input from the same brief')
    args = cli.parse_args()
    try:
        print(compose(args.brief,args.output_dir,args.explore,args.pick))
    except (OSError,ValueError,TypeError,KeyError) as exc:
        cli.error(str(exc))
