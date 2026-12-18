# 入夜开滑 · 商场合作路演

[PowerPoint 六页导图](../assets/templates/night-skate/references/preview.jpg) · [源场景](../assets/templates/night-skate/scene.json) · [选页与替换](template-library.md)

用于品牌活动、快闪与商场招商。模拟委托是让运营负责人批准两个周五夜场。先卖体验，再讲执行、分工和保本条件，最后提出具体档期请求。

| 页型 | 内容与排版 |
|---|---|
| poster | 主体在右的全幅运动照，左侧两行短标题。换图时先看眼睛、手和轮子的位置 |
| offer | 左侧票价与服务，右侧装备特写。数字与单位是两个文本框，涨到三位数时一起调整 |
| schedule | 荧光黄底，整场时长与时间表对读，核对各时段总长 |
| economics | 保本人数、三档报名和结余，右侧放临界上座率 |
| roles | 宽幅团队照配双栏分工，照片使用 `anchor: [0.5, 0.43]` |
| ask | 一句合作请求与续办条件。箭头只出现在结尾 |

钴蓝取自运动服，荧光黄呼应头盔和轮子。标题用微软雅黑粗体，Impact 用于票价和时长。图像与文字分别可选。

示例按 89 元票价减 19 元变动成本，每人贡献 70 元。固定成本 2,100 元，保本人数为 30，容量 40。修改票价、成本或容量时，重算人数、上座率、三档结余与结尾条件，按容量重设蓝条长度。这里的蓝条是原生矩形。

以上为虚构项目。新建样稿可运行 `python scripts/template_library.py build night-skate --output-dir output/night-skate`，换电脑后需重新检查系统字体和实际导图。
