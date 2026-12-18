"""Native demonstration data only. No customer project materials."""
def create_scene(theme):
    palette, styles = theme['palette'], theme['typography']
    pages = []

    def box(key, bounds, color, photo=False):
        elements.append(dict(elementId=key, elementType='shape', shapeName='rect',
                             bounds=bounds, fill=dict(type='solid', color=palette[color]),
                             picturePlaceholder=photo))

    def text(key, bounds, value, role='body', color='ink', bold=False, align='left'):
        style = styles[role]
        content = dict(text=value, fontFamily=style['family'], fontSize=style['size'],
                       color=palette[color], bold=bold, align=[align, 'middle'], lineHeight=1.1)
        elements.append(dict(elementId=key, elementType='text', bounds=bounds, content=content))

    def page(kind, section, title, source):
        nonlocal elements
        elements = []
        index = len(pages) + 1
        pages.append(dict(id=index, layout=kind, background=dict(type='solid', color=palette['paper']),
                          elements=elements))
        header, footer = theme['components']['header'], theme['components']['footer']
        text('栏目', header['tag'], section, 'label', 'blue', True)
        text('页码', [842, 22, 70, 23], f'{index:02}', 'label', 'muted', align='right')
        if title:
            text('主标题', header['title'], title, 'heading', bold=True)
            box('分隔线', header['rule'], 'line')
        box('页脚线', footer['rule'], 'line')
        text('来源', footer['source'], source, 'caption', 'muted')
        return theme['layouts'][kind]['slots']

    elements = []
    slots = page('cover', '校园节能实验   /   工程设计答辩', '',
                 '虚构项目与演示数据  ·  使用时请替换项目名称、计量口径和原始记录')
    box('封面侧线', [0, 0, 10, 540], 'blue')
    text('主标题', slots['title'], '教室照明的\n自适应调光系统', 'cover', bold=True)
    text('副标题', slots['subtitle'], '在相同课时内，按窗边与走道的自然光差异\n分别调节两组灯具。', 'body', 'muted')
    box('图表底', [528, 86, 391, 355], 'white')
    text('图名', [553, 106, 340, 40], '每间教室日均用电量（kWh）', 'label', bold=True)
    elements.append(dict(elementId='用电对比', elementType='chart', bounds=slots['chart'],
                         data=dict(cols=['控制方式','用电量'], rows=[['固定亮度',3.2],['分区调光',2.4]]),
                         series=[dict(type='bar',name='日均用电量',encode=dict(x='控制方式',y='用电量'))],
                         legend=False, dataSource=dict(status='demo',label='虚构照明实验'),
                         style=dict(minimum=0, maximum=4, majorUnit=1, dataLabels=True,
                                    pointColors=[palette['line'], palette['blue']], fontSize=14,
                                    textColor=palette['ink'], gridColor=palette['tint'])))
    slots = page('method', '控制方法', '两组灯具分别响应窗边和走道的光照变化',
                 '设计示例  ·  阈值和等待时间应依据实际场地确定')
    for i, ((x,y,w,h), (title, detail)) in enumerate(zip(slots['steps'], [
        ('采集照度','在两侧的代表座位上方\n分别记录照度。'),
        ('计算偏差','将两路测量值分别与\n设定目标比较。'),
        ('调整灯具','只改变偏差持续存在的\n分区，记录调整结果。')]),1):
        box(f'步骤底{i}', [x,y,w,h], 'white')
        box(f'步骤线{i}', [x,y,w,4], 'blue')
        text(f'序号{i}', [x+18,y+20,215,28], f'0{i}', 'body','blue',True)
        text(f'步骤{i}', [x+18,y+57,223,43], title, 'body',bold=True)
        text(f'说明{i}', [x+18,y+106,224,80], detail, 'label','muted')
        if i < 3:
            text(f'方向{i}', [x+w,y+78,44,42], '→', 'body','blue',align='center')
    box('提示底', slots['note'], 'warm')
    text('提示', [65,399,823,51], '短时间遮挡会引起读数波动。控制器等待偏差持续出现后再调光。','label',bold=True)
    slots = page('prototype', '实验设计', '用相同课表对比固定亮度与分区调光',
                 '实验方案示例  ·  照片位仅用于插入真实布置图，不作为实验已完成的证明')
    box('现场照片', slots['photo'], 'tint', True)
    text('图片说明', slots['caption'], '预留照片位  /  两个照度测点与分区灯具', 'caption','muted')
    for i, ((x,y,w,h), (title,detail)) in enumerate(zip(slots['details'],[
        ('固定对照条件','教室、课时和灯具数量保持一致。'),
        ('同步记录能耗与照度','每组记录十个教学日，逐日核对课表。'),
        ('复查异常值','单列临时停课和设备离线的时段。')]),1):
        box(f'分隔{i}', [x,y,w,1], 'line')
        text(f'小标题{i}', [x,y+10,w,34],title,'body','blue',True)
        text(f'说明{i}', [x,y+45,w,40],detail,'label','muted')
    slots = page('results', '对照结果', '示例中，分区调光使日均用电量降低四分之一',
                 '演示数据  ·  每组 10 个教学日，每天开课 8 小时，日均用电量为组内总量除以天数')
    text('指标名称', [46,169,266,28], '日均用电量降幅', 'label','muted')
    text('降幅', [45,206,265,96], '25%', 'metric','blue')
    text('计算式', [46,312,284,56], '（3.2 − 2.4）÷ 3.2', 'label','ink')
    rows = []
    for r, values in enumerate([['控制方式','教学日','总量 / kWh','日均 / kWh'],
                                ['固定亮度','10','32','3.2'],['分区调光','10','24','2.4']]):
        rows.append([dict(text=v,fontSize=15,align=['center','middle'],bold=(r==0 or r==2),
                          color=palette['white' if r==0 else 'ink'],
                          fill=dict(type='solid',color=palette[['ink','white','tint'][r]])) for v in values])
    elements.append(dict(elementId='用电记录',elementType='table',bounds=slots['table'],
                         columnWidths=[.26,.19,.27,.28],rowHeights=[.3,.35,.35],rows=rows))
    text('边界', slots['note'], '这组数据只描述两段示例课表。跨季节节能效果还需要更长周期的记录。','label','muted')
    slots = page('limitations', '局限与后续实验', '下一轮实验要分清天气、占用和设备误差',
                 '后续计划  ·  所有测量与验证均为虚构示例')
    for i, ((x,y,w,h),(title, detail)) in enumerate(zip(slots['items'],[
        ('天气差异','按晴天和阴天分别比较两种控制方式的用电量。'),
        ('座位占用','分开记录满座、半满与空教室，检查空间差异。'),
        ('测点漂移','每周交换传感器位置，核对同一位置的读数差。')]),1):
        box(f'条目底{i}',[x,y,w,h],'white')
        text(f'编号{i}',[x+23,y,64,h],f'0{i}','body','blue',True)
        text(f'因素{i}',[x+96,y,180,h],title,'body','ink',True)
        text(f'行动{i}',[x+284,y,w-304,h],detail,'body','muted')
    return dict(version=1, title='教室照明实验 · 虚构示例', size=theme['canvas'],
                template_file='template/template.json', pages=pages)
