# 青白之间 · 当代青瓷小展

[PowerPoint 六页导图](../assets/templates/celadon-gallery/references/preview.jpg) · [源场景](../assets/templates/celadon-gallery/scene.json) · [选页与替换](template-library.md)

适合展览、器物图册和工艺项目。模拟委托是给社区美术馆提案，使用 12 件当代作品组织一条观看路线。没有借展目录时，明确区分设想与馆藏。

| 页型 | 内容与排版 |
|---|---|
| frontispiece | 原生竖排展名、细副题和印文，背景器物保持完整 |
| sequence | 左侧提问，右侧按观看顺序分组，并列件数 |
| surface | 水平放大材质，下面用短展签提示观察细节 |
| gesture | 手部动作竖图和说明并置，保留手、器物与接触处 |
| space | 展厅横幅与动线，示意图不作施工依据 |
| invitation | 色样与观众参与方式，落实开放时间和预约条件 |

主标题用华文中宋，印文用楷体。设置 `content.direction` 为 `vertical` 后直接输入一段短中文，无需逐字手动换行。长展名先改高度和字号，检查是否挤出边框。色样是六个可编辑的原生矩形。替换为真实作品时使用获准原图，根据已授权清单核对作者、出处、年代与件数。

以上为虚构项目。新建样稿可运行 `python scripts/template_library.py build celadon-gallery --output-dir output/celadon-gallery`，换电脑后需重新检查系统字体和实际导图。
