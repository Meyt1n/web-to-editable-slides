"""Rebuild the alternative retail case with original editable illustrations."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from layout_studio import COLORS, Page, flow, share, render, NUM, MONO

BASE = json.loads((ROOT/'assets/templates/retail-review/scene.json').read_text('utf8'))
PARTS = json.loads((HERE/'share.json').read_text('utf8'))['pages']
PALETTE = dict(floor='#1E4052', mesh='#3D5E6B', wood='#529C9A', ember='#CF502D',
               stone='#9EBBB8')


def poly(p,name,points,color):
    x,y = map(min,zip(*points))
    xmax,ymax = map(max,zip(*points))
    d = 'M '+' L '.join(f'{u-x:.3f} {v-y:.3f}' for u,v in points)+' Z'
    p.path(name,[x,y,xmax-x,ymax-y],d,color,[xmax-x,ymax-y])


def furniture(p):
    """Project the desk and chair and draw visible faces back to front."""
    def iso(x,y,z):
        return 627+(x-y)*2.26,230+(x+y)*.955-2.08*z

    def solid(name,x,y,z,w,h,t,colors):
        top=[iso(x,y,z+t),iso(x+w,y,z+t),iso(x+w,y+h,z+t),iso(x,y+h,z+t)]
        bottom=[iso(x,y,z),iso(x+w,y,z),iso(x+w,y+h,z),iso(x,y+h,z)]
        poly(p,name+'右',[top[1],top[2],bottom[2],bottom[1]],colors[1])
        poly(p,name+'左',[top[2],top[3],bottom[3],bottom[2]],colors[2])
        poly(p,name+'顶',top,colors[0])

    poly(p,'投影面',[iso(x,y,0) for x,y in [(-10,-10),(130,-10),(130,134),(-10,134)]],'floor')
    for k in range(0,121,15):
        for dim in range(2):
            points=[(k,-9),(k+.26,-9),(k+.26,130),(k,130)]
            poly(p,f'网格{dim}-{k}',[iso(y,x,0) if dim else iso(x,y,0) for x,y in points],'mesh')
    desk=['paper','jade','wood']
    for j,(x,y) in enumerate([(5,5),(110,5),(5,50),(110,50)]):
        solid('桌脚'+str(j),x,y,0,5,5,70,desk)
    solid('横档',6,50,61,108,4,9,desk)
    solid('侧档',109,7,61,4,45,9,desk)
    solid('桌面',0,0,70,120,60,4,desk)
    poly(p,'拼缝',[iso(x,y,74) for x,y in [(59.8,0),(60.2,0),(60.2,60),(59.8,60)]],'wood')
    chair=['gold','ember','fire']
    for j,(x,y) in enumerate([(38,81),(78,81),(38,119),(78,119)]):
        solid('椅脚'+str(j),x,y,0,4,4,42,chair)
    solid('座面',36,79,42,48,46,4,chair)
    for j,x in enumerate([38,78]):
        solid('椅背'+str(j),x,119,46,4,4,26,chair)
    solid('靠背',36,119,65,48,5,17,chair)
    for i in range(11):
        x=12*i
        poly(p,'标尺'+str(i),[iso(x,-10,74),iso(x+.45,-10,74),iso(x+.45,-13,74),iso(x,-13,74)],'stone')
    poly(p,'尺度',[iso(0,-11,74),iso(120,-11,74),iso(120,-11.45,74),iso(0,-11.45,74)],'stone')


def cover():
    p=Page('perspective','两季各签收三千件，退货从 180 件增加到 252 件。先看退货台账，再看一把椅子。今天请经营会决定要不要试改折叠桌的商品页。','ink',PALETTE)
    furniture(p)
    t=p.text
    p.block('小标',[44,42,15,15],'fire')
    t('栏目','拾间家居     /     经营复盘',[74,31,350,37],16,'paper',bold=True)
    t('主标题','桌子放得下，\n椅子呢？',[38,123,389,166],55,'paper',bold=True,line=1.14)
    t('议题','二季度多退了 72 件商品。\n先从折叠桌的尺寸说明查起。',[45,309,344,83],19,'light',line=1.35)
    t('尺长','120 cm',[746,54,140,38],18,'light',MONO)
    t('期别','Q2',[42,438,83,66],39,'fire',NUM,True)
    t('说明','虚构经营案例    /    家具示意图',[140,452,380,40],13,'light')
    return p


def trend():
    p=Page('trend',BASE['pages'][1]['notes'])
    p.header('签收后 30 天内的退货率','每月都签收一千件，六月退了一百件')
    chart=next(e for e in BASE['pages'][1]['elements'] if e['elementType']=='chart')
    chart['bounds']=[35,243,884,214]
    chart['series'][0]['fill']=COLORS['coral']
    chart['style'].update(background=COLORS['paper'],textColor=COLORS['ink'],gridColor=COLORS['line'],fontSize=14)
    p.elements.append(chart)
    for j,(season,rate,n) in enumerate([('一季度','6.0%',180),('二季度','8.4%',252)]):
        x=42+j*441
        p.block(season+'基准',[x,143,434,77],'light' if not j else 'ink')
        p.text(season,season,[x+19,157,91,48],17,'ink' if not j else 'paper',bold=True)
        p.text(season+'比率',rate,[x+109,147,141,65],37,'ink' if not j else 'fire',NUM,True)
        p.text(season+'分母',f'{n} / 3,000 件',[x+250,157,168,48],16,'ink' if not j else 'paper',align='right')
    p.caption('虚构台账    /    按签收月归属，均观察满 30 天。二季度退货率比一季度高 2.4 个百分点。')
    return p


def plan_view():
    p=Page('technical','用一张等比例的俯视图做试验。图中桌面为 120 × 60 厘米，从桌边起另留 60 厘米只是一种演示情景。实际要请用户按自己的家具和空间测量。','ink',PALETTE)
    p.header('商品页改版草图','桌深 60 厘米，拉开椅子还要留多少？',True)
    t=p.text
    x,y=125,178
    p.block('桌面',[x,y,264,132],'light')
    p.block('折线',[x+132,y,1,132],'wood')
    for j in range(13):
        p.block(f'宽度刻度{j}',[x+22*j,167,1,8 if j%3==0 else 4],'light')
        p.block(f'深度刻度{j}',[396,y+22*j,8 if j%3==0 else 4,1],'light')
    t('桌长','120 cm',[171,130,172,33],16,'paper',MONO,True,'center')
    t('桌深','60 cm',[414,221,87,43],16,'paper',MONO,True)
    t('余量','60 cm',[414,349,87,43],16,'fire',MONO,True)
    t('家具名称','折叠桌',[135,222,244,43],18,'ink',bold=True,align='center')
    p.block('椅面',[209,334,96,87],'fire','roundRect')
    p.block('椅背',[204,413,106,12],'gold','roundRect')
    for j in range(17):
        p.block('边界'+str(j),[125+j*16,442,8,1.5],'fire')
    for j in range(9):
        p.block('左边'+str(j),[125,315+j*15,1,8],'stone')
        p.block('右边'+str(j),[388,315+j*15,1,8],'stone')
    for j,(k,v) in enumerate([('旧版只列商品尺寸','桌面长 120 厘米、深 60 厘米。'),
                  ('新版增加使用场景','从桌边再量 60 厘米。拉开椅子时，\n会不会挡住门或过道？')]):
        top=157+j*141
        p.block('线'+str(j),[533,top,376,1],'mesh')
        t('版本'+str(j),k,[532,top+13,384,45],21,'fire' if j else 'paper',bold=True)
        t('场景'+str(j),v,[534,top+60,387,73 if j else 43],17,'light',line=1.23)
    p.caption('等比例示意    /    额外 60 厘米为试验页中的例子，实际使用空间要按自家桌椅测量。',True)
    return p


def trial():
    p=Page('experiment','按访客随机分配并固定版本。上线前根据基线确定样本量、转化底线与停止条件。两周是首轮招募期，待签收观察窗结束后再分析。')
    p.header('试验设计','同一款折叠桌，只改尺寸说明')
    # Two mirrored arms share one origin and one decision point.
    for j,(tag,arm,caption,c) in enumerate([
            ('A','保留旧版','只列长、宽、高','green'),
            ('B','试用新版','增加拉椅空间示意','coral')]):
        y=148+151*j
        path='M0 90 C55 90 40 0 100 0 L100 10 C43 10 57 100 0 100 Z' if not j else 'M0 0 C55 0 40 90 100 90 L100 100 C43 100 57 10 0 10 Z'
        p.path('分组'+tag,[201,201+j*78,116,79],path,c)
        p.block('组别'+tag,[326,y+22,72,72],c,'ellipse')
        p.text('标记'+tag,tag,[326,y+27,72,61],31,'paper',NUM,True,'center')
        p.text('名称'+tag,arm,[420,y+13,212,42],22,c,bold=True)
        p.text('差异'+tag,caption,[421,y+58,219,35],16,'ink')
    p.text('访客','访客随机等分',[43,226,150,42],19,'ink',bold=True)
    p.text('分组规则','每人固定一个版本',[44,275,151,33],14,'muted')
    p.block('分隔',[641,154,1,240],'line')
    p.text('指标','观察两项指标',[677,155,242,42],20,'ink',bold=True)
    p.text('退货率','尺寸退货率',[677,218,229,34],16,'coral',bold=True)
    p.text('口径一','尺寸退货件数 ÷ 签收件数',[677,256,247,29],14,'muted')
    p.text('转化率','支付转化率',[677,312,229,34],16,'green',bold=True)
    p.text('口径二','支付人数 ÷ 分组访客数',[677,350,247,29],14,'muted')
    p.block('底线',[43,434,873,1],'line')
    p.caption('试验计划    /    运营组保持两边的价格、渠道与活动条件一致。')
    return p


def appendix():
    p=Page('ledger','从台账核对。116 除以 252 是二季度全部退货中的占比。新增 54 除以新增 72 是增量占比。两个数字回答不同问题。')
    p.header('附录    /    退货台账','为什么同一个原因，既占 46% 又占 75%？')
    table=next(o for o in BASE['pages'][2]['elements'] if o['elementType']=='table')
    table['bounds']=[44,157,493,279]
    for r,row in enumerate(table['rows']):
        for cell in row:
            cell['fill']=p.fill('ink' if r==0 else 'light' if r==5 else 'paper' if r%2 else 'white')
            cell['color']=p.colors['white' if r==0 else 'coral' if r==1 else 'ink']
    p.elements.append(table)
    for j,(label,formula) in enumerate([('当季退货中，尺寸不合占多少？','116 ÷ 252 ≈ 46%'),
                                        ('新增退货中，尺寸不合占多少？','54 ÷ 72 = 75%')]):
        y=160+j*145
        p.block('线'+str(j),[581,y,332,1],'line')
        p.text('口径'+str(j),label,[581,y+15,337,40],17,'muted')
        p.text('算式'+str(j),formula,[578,y+59,349,61],30,'ink' if not j else 'coral',NUM,True)
    p.caption('虚构台账    /    每件退货只归一个首要原因。各项增量合计 72 件。')
    return p


def decision():
    p=Page('decision','建议批准两周的试投。改版只针对折叠桌。数据组报告实际分母和不确定性，样本不足时按预案延长。试验未完成前不能承诺降幅。','ink',PALETTE)
    p.block('小标',[44,35,13,13],'fire')
    p.text('栏目','经营会决议',[71,25,404,31],14,'light',bold=True)
    p.text('主标题','先试投两周，签收满 30 天再看结果',[40,62,880,66],36,'paper',bold=True)
    for j,(label,detail) in enumerate([('商品组核实尺寸','确认实物与示意图一致。'),
                ('运营组上线两版','两周内按访客随机分组。'),('数据组复盘','签收满 30 天后比较两组。')]):
        x=45+j*293
        p.block('线'+str(j),[x,233,292,1],'wood')
        p.block('节点'+str(j),[x,227,13,13],'fire','ellipse')
        p.text('序号'+str(j),f'0{j+1}',[x,166,114,52],27,'fire',MONO,True)
        p.text('安排'+str(j),label,[x,257,276,44],20,'paper',bold=True)
        p.text('内容'+str(j),detail,[x,305,277,34],16,'light')
    p.block('决策底',[44,384,872,73],'light')
    p.text('推广条件','尺寸退货率下降，且支付转化率守住预设底线，才考虑扩大范围。',[65,392,831,56],20,'ink',bold=True)
    p.caption('上线前确定样本量、转化底线和停止条件。样本不足时延长观察。',True)
    return p


def create(output):
    pages=[cover(),trend(),share(PARTS[0],'units'),flow(PARTS[1]),plan_view(),trial(),decision(),appendix()]
    with TemporaryDirectory() as tmp:
        return render(pages,'拾间家居  二季度经营复盘',Path(tmp),output)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--output-dir',type=Path,required=True)
    print(create(cli.parse_args().output_dir))
