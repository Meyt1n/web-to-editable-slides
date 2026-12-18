# Web to Editable Slides

**用 Codex 把项目资料做成可编辑的 PowerPoint，也能直接改已有 PPTX 中的文字、图片、表格和图表。**

[![CI](https://github.com/Meyt1n/web-to-editable-slides/actions/workflows/validate.yml/badge.svg)](https://github.com/Meyt1n/web-to-editable-slides/actions/workflows/validate.yml) · [MIT](LICENSE) · [开始使用](#开始使用) · [实际效果](#实际效果) · [开发与验证](#开发与验证)

从[七套模板、48 种页型](references/template-library.md)中选页，按参考图还原，或从主题开始设计。默认交付 PPTX、源工程、预览和可编辑性报告。已有成稿可[只修改指定对象](references/local-edit.md)。

![虚构立项答辩《潮尺》的 PowerPoint 实际导图，含封面、结构分解、五帧演算和现场试验计划](assets/templates/tide-field-notes/references/preview.jpg)

《潮尺》模拟了一场六分钟的科研立项答辩。设备和现场均为概念示意，文字、五帧数据表和经费图表可直接编辑。[模板与页型](references/tide-field-notes.md) · [实际导图检查](references/verification.md)

## 开始使用

在 Codex 对话中使用 `$skill-installer` 安装仓库根目录的 Skill。

```text
$skill-installer 从 https://github.com/Meyt1n/web-to-editable-slides 安装这个技能，技能位于仓库根目录。
```

安装为个人 Skill 后，本机的其他 Codex 项目也能调用它。在 Codex 输入框中键入 `$` 并选择 `web-to-editable-slides`，再输入制作需求。

```text
$web-to-editable-slides 制作一套「社区修补工作坊」介绍 PPT。
面向社区组织者，约6页，用于现场讲解，风格温暖简洁。
其他设计由你决定，必要时集中问我几个问题。
```

已有逐页参考图时，可以上传附件并直接指定还原要求。

```text
$web-to-editable-slides 把附件中的参考图按顺序做成可编辑 PPT，保留原版式。
```

如果技能列表里还没有出现 `web-to-editable-slides`，重启 Codex 后再输入 `$` 查找。[Codex Skill 官方文档](https://learn.chatgpt.com/docs/build-skills)

Codex 会按需选模板、准备配图并检查导出结果。你不需要先去网页版生成图片、手工编写 JSON 或逐步运行脚本，也不用另配视觉模型或提供 API Key。

做立项答辩时可以指定「用潮尺风格，先讲现场难题，再用一组模拟输入解释算法，分开写目标和实测结果」。已有实验结果时可选择[科研结项模板](references/research-engineering-defense.md)。

做系统设计或课程实测汇报时，可以指定「用启衡 AIOS 的灰紫学术像素风」。模板包含毛笔标题、点阵短标签、阶梯卡片和数据配实机截图的版式。需要跨电脑放映时，也可直接要求每页一张图的 PPT。 [查看启衡式模板](references/qiheng-pixel.md) · [图片版流程](references/verification.md#图片放映版)

做访谈、地方调研或社会实践汇报时，可以指定「用《从家庭作坊到产业升级》的旧纸剪贴簿风，保留相框，照片我自己加」。[查看模板样例](#旧纸剪贴簿模板样例)

<details>
<summary>手动安装</summary>

可以把本地 Skill 目录放到 `~/.agents/skills/web-to-editable-slides/`。Windows 上对应 `%USERPROFILE%\.agents\skills\web-to-editable-slides\`。在该目录下直接保留 `SKILL.md` 及其配套脚本、参考说明和素材。

在 macOS、Linux 或 Git Bash 中，可以用 Git 克隆到个人技能目录。

```bash
git clone https://github.com/Meyt1n/web-to-editable-slides.git ~/.agents/skills/web-to-editable-slides
```

在 Windows PowerShell 中，可以用 `$env:USERPROFILE` 定位个人技能目录。

```powershell
git clone https://github.com/Meyt1n/web-to-editable-slides.git (Join-Path $env:USERPROFILE '.agents\skills\web-to-editable-slides')
```

已有安装时沿用原位置，避免出现同名 Skill。

</details>

## 三种使用方式

| 你提供什么 | Codex 会做什么 | 示例要求 |
|---|---|---|
| 主题、资料或大纲 | 选用模板或定制代表页，按需生图，再编译与验收 | 「做一套6页的产品介绍，其他设计由你决定」 |
| 逐页参考图及原提示词（如有） | 提取共性模板，保留对应页的排版、字体层级与阅读顺序 | 「按附件顺序复刻，文字和流程尽量原生可编辑」 |
| 已有 PPT | 沿用现有风格修改、增页，或学习字体、背景与动画 | 「保持这份PPT的风格，补两页实施计划」 |

有明确参考时，默认保留其页面骨架；需要重新编排时按你授权的范围调整。已有实物照片、界面或数据时优先使用原始资料，生成素材与真实证据分别记录。

按参考图制作时，**图片回到原图位，文字回到原字位**：Codex自主建立模板，按原比例与位置排版；普通照片、插画由内置imagegen根据参考局部生成相同或相似的独立素材，正文保持原生可编辑。用户提供的整页参考直接登记，不重新生图替换它。开工前尽量一次问齐影响方案的问题，并推荐适合用途的编辑与动画方案；确定方向后持续执行。

## 工作方式

```mermaid
flowchart LR
    A[主题与资料] --> B[集中沟通与方案推荐]
    R[逐页参考图] --> B
    B -->|复用模板| E[原生重建]
    B -->|从主题创作| C[内置imagegen生成参考图]
    B -->|已有逐页参考| D[锁定版式与图文区域]
    C --> D
    D --> G[自建模板与独立配图]
    G --> E[原生重建]
    E --> F[位置类型检查与实际导图]
    F -->|需要修复| E
```

设计、视觉理解和工具调用由当前 Codex 完成；仓库脚本负责保存进度、准备字体、编译文件和检查依赖。任务中断后可以从已有结果续跑，提示词或参考图变化会使相关步骤失效，避免沿用过期结果。

仓库自带通用原生后端，直接从场景生成 PPTX 和自包含 PPTD，默认导出无需额外的 PPTD/WASM 插件。Codex 优先发现桌面版提供的运行时，再选择依赖完整的工作区环境；任务、依赖和产物都放在活跃工作区。

详细说明：[Codex 执行约定](references/codex.md) · [自动制作流程](references/automation.md) · [原生后端](references/native-scene.md)

集中提问与推荐见[开工前沟通](references/briefing.md)，保留原图版式、局部生图和区域校验见[忠实还原](references/reference-fidelity.md)。位置与类型检查用于发现已声明区域的漂移，不能自动证明图片、字体或每个像素都与原图相同；仍需Codex逐页看实际导图。

## 能做什么

| 能力 | 当前实现 |
|---|---|
| 可编辑内容 | 原生文本框、基础形状、自由曲线路径、流程连接线、简单表格，以及柱形、折线和散点图 |
| 字体搭配 | OFL 字库与角色搭配，含旧纸模板的毛笔、宋体、手写图注和数字字体。按实际文案检查缺字并冻结变量字重 |
| 背景设计 | 水墨、暖纸、技术网格三种分层配方；3张原创无字背景，附提示词、适用页型与正文安全区 |
| 模板复用 | 提取配色、字体、网格、组件和页型，在共同设计规则内变化布局 |
| 参考忠实度 | 独立登记用户参考；检查图文区域的类型、位置、尺寸、素材及提示词依赖，复核实际PPTX；支持原比例与明确的裁切/留边映射 |
| 讲解动画 | 错峰入场、流程推进、左右对比、证据揭示、重点强调、状态替换及逐词/分笔画；8种原生元素效果，默认页切换为 fade |
| 检查与恢复 | 环境预检、依赖哈希、提示词快照、逐页对照、动画时序与兼容切换分支检查、完成凭据 |

参考：[字体、背景与动画](references/art-direction.md) · [手写制作与动画](references/handwriting.md) · [版式库](references/layout-library.md) · [模板提取](references/template-extraction.md) · [逐页还原](references/reference-fidelity.md)

动画选型与公开源码研究见[动画设计](references/motion-design.md)，六页可运行样本见[动画小样](examples/motion-lab/README.md)。PowerPoint嵌字或另存后，自动流程会比较动画目标、效果、点击组和时序，避免文件能打开却丢失动画。

## 实际效果

### 用同一份材料试排不同版式

左边是《拾间家居》原来的季度复盘，右边是围绕“桌子放得下，椅子呢？”重新设计的版本。封面用 PowerPoint 形状画桌椅，正文把 72 件新增退货逐一点出，方案页再从上方看拉椅空间。

![家居复盘封面、退货构成与商品页改版前后](examples/layout-studio/comparison.jpg)

[八页全览](examples/layout-studio/preview.jpg) · [同题六种构图](examples/layout-studio/variants.jpg) · [原创设计与输入格式](references/original-composition.md)

```powershell
python examples/layout-studio/retail.py --output-dir output/retail-story
python scripts/layout_studio.py examples/layout-studio/share.json --explore --output-dir output/options
python scripts/layout_studio.py output/options/brief.json --pick 1 4 --output-dir output/selected
```

第二条命令给同一组数字试排点阵、比例条和分数，再把其中的 54 件按商品拆开。第三条命令选第一种构图和拆解页，另存可编辑的两页稿。也能给同一张图片试排竖排展签和横幅图版。原有七套模板仍可独立调用。

### 三种模拟委托的 PowerPoint 实际导图

![运动路演、青瓷展和家居退货复盘分别采用运动摄影、器物展册与原生数据图表](assets/templates/preview-projects.jpg)

| 模拟委托 | 视觉与编辑重点 | 六页实际预览 |
|---|---|---|
| [入夜开滑](references/night-skate.md) | 商场合作，票价、场次、分工与保本人数。宽图可调整裁切位置 | [运动路演](assets/templates/night-skate/references/preview.jpg) |
| [青白之间](references/celadon-gallery.md) | 社区美术馆策展。中文原生竖排，器物、釉面、动作与空间交替 | [青瓷展册](assets/templates/celadon-gallery/references/preview.jpg) |
| [拾间家居](references/retail-review.md) | 经营复盘，区分新增占比与总体占比。含原生折线、柱图、表格和俯视图 | [季度复盘](assets/templates/retail-review/references/preview.jpg) |

以上委托和数据均为虚构。前两套的七张独立图片由内置 ImageGen 生成。[模板检索、生成和选页](references/template-library.md) · [实际导图检查](references/verification.md)

### 科研立项与工程结项

[潮尺](references/tide-field-notes.md)有 10 种页型，支持按对象名称替换 6 张独立配图。选页计划会列出沿用的示例数据与备注。改稿后可对比 PowerPoint 实际导图，检查未授权页面是否变化。[工程结项](references/research-engineering-defense.md)用虚构照明实验演示 5 种基础页型，包括原生图表、方法流程和原型照片位。

```powershell
python scripts/template_library.py list --query "立项答辩"
python scripts/template_library.py build tide-field-notes --output-dir output/tide
python scripts/template_library.py build engineering-defense --output-dir output/experiment
```

[按需选页与换图](references/template-library.md) · [只改现有成稿](references/local-edit.md) · [社区修补工作坊从生图到验收的完整试跑](examples/auto-workshop/README.md)

### 启衡 AIOS 灰紫像素模板样例

以下四页来自《启衡 AIOS》课程汇报，依次为系统架构、答疑调度实测、传统 OS 与 AIOS 的时延对比、未来展望。实测页把可编辑数据表和 QEMU 实机截图放在同一页，页底概括结果。

[![启衡 AIOS PPT 的四张代表页，展示灰紫像素背景、毛笔标题、系统架构和实测图表](examples/qiheng-aios/preview.jpg)](examples/qiheng-aios/preview.jpg)

[模板与字体搭配](references/qiheng-pixel.md) · [六种页型预览](assets/templates/qiheng-pixel/references/preview.jpg) · [生成可编辑样片](references/qiheng-pixel.md#使用模板包)

### 旧纸剪贴簿模板样例

这套样片沿用《从家庭作坊到产业升级》的旧纸底纹、朱红毛笔标题和撕边纸。9 种页型涵盖封面、访谈问答、前后对比、现场走访和总结。拍立得相框留空，使用时可插入自己的照片。

[![旧纸剪贴簿 PPT 模板的 9 页 PowerPoint 导图，展示访谈时间线、前后对比、走访照片位与结语](assets/templates/fieldwork-scrapbook/references/preview.jpg)](assets/templates/fieldwork-scrapbook/references/preview.jpg)

[模板与字体搭配](references/fieldwork-scrapbook.md) · [生成可编辑样片](references/fieldwork-scrapbook.md#实际套用)

### 更多示例

| 示例 | 展示内容 | 查看 |
|---|---|---|
| 修补日 | Codex 自主设计、实际生图、纠偏重试、四种页型重建与 PowerPoint 验收 | [完整过程](examples/auto-workshop/README.md) · [参考/成品对照](examples/auto-workshop/comparison.jpg) |
| 邻里共读 | 独立新主题试跑；30个原生对象、一个5×2表格，最终无位图 | [实际预览](examples/auto-workshop/forward-test-preview.png) · [验证记录](examples/auto-workshop/validation.json) |
| 字体与背景小样 | 六款字体、深浅背景、知识点与问答动画 | [五页小样](examples/style-lab/README.md) · [预览](examples/style-lab/preview.jpg) |
| 拾光书屋 | 五页参考图到可编辑稿，保留空间分区、流程与活动表格 | [制作记录](examples/reading-room/README.md) · [逐页对照](examples/reading-room/comparison.jpg) |

其他示例：[八种原生版式](examples/design-gallery/README.md) · [模板提取与复用](examples/template-extraction/README.md) · [绿芽概念演示](examples/green-sprout/README.md)

「更多示例」中的项目采用虚构或自行制作的内容。原始用户资料、私人对话和参考文件的私有拆包内容不包含在素材库中。

## 交付与边界

成品包含可编辑 PPTX、完整源工程、预览和逐页可编辑性说明。PPTD 的 manifest、`pages/`、`media/`及引用依赖需要一起保留；字体子集与许可随工程提供。

- **可编辑性按对象说明。** 文字、流程、表格等尽量使用原生对象；复杂照片、木纹和插画可保留为独立图片，其内部不能分别编辑。
- **参考还原保留必要近似。** 生图字形、纸纹和手绘细节不保证逐像素一致，近似会记入模板或对照记录。
- **实际导图与结构检查分别验收。** PowerPoint 等本机播放器用于检查最终 PPTX；仅通过 ZIP/XML 检查，不代表已经完成视觉验收。
- **兼容性按实测记录。** 当前公开实测包括 Windows PowerPoint；WPS、Keynote 和复杂复合动画需要单独测试，不能由一个播放器的结果推断。

原生后端会明确拒绝暂未实现的字段或效果。支持范围与验证限制见[后端说明](references/native-scene.md)和[导出检查](references/verification.md)。

## 开发与验证

日常制作交给 Codex 执行；以下用于开发和离线重放已有设计。

需要 Python 3.10+ 与 `requirements.txt` 中的依赖。先用 `scripts/doctor.py --workspace <工作区>`选择解释器；下面的 `python` 指依赖完整的该解释器，输出目录须为新目录。

```bash
python -m unittest discover -s tests -v
python scripts/auto_deck.py compile examples/auto-workshop/project --output-dir output/workshop-replay
python scripts/check_pptx.py output/workshop-replay/deck.pptx --require-fade
```

已在两个工作目录验证 Codex 能识别同一个个人 Skill。用随附的「修补日」示例成功导出 4 页 PPTX 和 PPTD，PPTX 结构检查通过。

离线重放使用已保存的场景与素材，不会重新生图；新主题由 Codex 自主规划、调用 imagegen 和读图，再使用同一后端导出。`template_pack.py`负责整理读图结论，本身不执行图像识别。

[GitHub Actions](https://github.com/Meyt1n/web-to-editable-slides/actions/workflows/validate.yml) 在 Python 3.10、3.12 上运行测试与示例重放，覆盖字体、路径、原生对象、动画引用及工作流状态。本地还完成了复用四种页型的30页、520个对象结构压力试验；这不等于30页独立设计或逐页视觉验收，详见[实测记录](examples/auto-workshop/validation.json)。

## 开源与素材许可

原创脚本、Skill说明和提示词采用 [MIT](LICENSE)。自生成图片在可许可的权利范围内随仓库提供；字体单独适用 SIL OFL 1.1，来源与许可见[第三方说明](THIRD_PARTY_NOTICES.md)。

欢迎使用虚构或有授权的资料提交改进，请保留复现步骤、实际预览和验证记录。
