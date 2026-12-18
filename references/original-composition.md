# 从内容设计原创版式

当用户授权重新构图或从零开始时使用。局部改字、逐页还原和用户已选定的样稿仍遵循原来的边界。

## 先找有用的画面

1. 把这一页写成观众会问的一句话，找出能直接回答它的物件、动作、数据或照片。标题和备注区分事实、推测、试验条件。先保留口径与出处，再删重复说明。
2. 固定事实做两种草图。改变观看方向、图文主次或读数方式。例如家具从轴测图切到俯视图，展览从看一件器物切到看展厅动线，实验从时间曲线切到样本分组。单纯换色、加图标、把列数从三改成四，无法展示这种差别。
3. 选能解释材料的构图。缩小到约 320 像素宽，看第一眼落在哪，能否认出主题。再看原尺寸，核对图中的尺寸、数量、标签、裁切和来源。把上一页、这一页、下一页放在一起，看观众能否顺着同一件事往下读。保留必要的对照结构。
4. 正式稿只留下选定的构图。需要新视觉资产时按 [Skill 的制作流程](../SKILL.md)创作和核验。几何信息用[原生场景](native-scene.md)表达。不要把效果图当成实拍，或把整页导图塞回成稿。

## 一张桌子贯穿八页

[左旧右新对照](../examples/layout-studio/comparison.jpg) · [八页导图](../examples/layout-studio/preview.jpg) · [可运行源码](../examples/layout-studio/retail.py)

- 封面让人先看到椅子。`furniture` 将桌椅顶点投影成有名称的 PowerPoint 自由形状，桌面、桌脚、椅背均可改色。第五页把视角移到上方，图中桌长 120 厘米、桌深 60 厘米，长宽按相同比例绘制。额外预留 60 厘米仅是试验场景。
- 解释 75% 时，72 个圆点排成 12 列，每列 6 个。前 9 列高亮，下一页只拆这 54 件。完整退货台账放在附录，便于核对 116 / 252 和 54 / 72 两种口径。商品页漏写拉椅空间是否导致退货，仍需试验。
- 折线、台账用原生图表和表格。轴测图、计数点、分支和尺寸标线为普通形状。改一个数字不会联动其他图形。改数据需同时更新标题、备注、来源与底表，重建后核对。用户已在 PPTX 手改过时先按[局部改稿](local-edit.md)保留改动。

## 同题试排和选页

以下命令从 Skill 根目录运行，各输出目录须为新路径。[简报示例](../examples/layout-studio/share.json)包含两条虚构数据。`compare.py` 另加一张已有的青瓷展厅概念图，生成[六页对照稿](../examples/layout-studio/variants.jpg)。

```powershell
python examples/layout-studio/retail.py --output-dir output/story
python examples/layout-studio/compare.py --output-dir output/options
python scripts/layout_studio.py output/options/brief.json --pick 1 4 6 --output-dir output/chosen
python scripts/layout_studio.py examples/layout-studio/share.json --explore --output-dir output/numbers
```

- 自己的简报用 `python scripts/layout_studio.py brief.json --explore --output-dir output/try`。输出含 `deck.pptx`、`scene.json`、模板、独立媒体、`brief.json` 与 `variants.json`。复制整个工程可继续生成。
- `--explore` 列出数据允许的候选。按 `variants.json` 的 `input_page` 分组，每组按输入顺序选一个 `page`。上例 1、4、6 分别为点阵、分流和横幅。页码指原始输出顺序，竖排图版没有可见页号。选页会从同一份简报重新生成并保存布局选择，无法读取手改过的候选文件。换数据后重新试排。
- 不带两种参数时，每条输入只出一页。`layout` 省略或填 `auto` 时自动选择。可以填下表的布局名。使用 [PowerPoint 导图和视觉检查](verification.md)确认结果。候选稿刻意混排不同风格时，仍需逐项核对标题样式提示。

## 简报字段

根对象含 `title` 和非空 `pages` 数组。每页必填 `kind`、`section`、`title`、`source`、`notes`，分别是关系类型、栏目、结论、可见出处和讲者备注。文本使用单行，数字页标题最多约 31 个汉字，摄影页标题 10 个。脚本只排版，不从数字推断标题。

| kind | 其他字段 | 候选和选择依据 |
|---|---|---|
| `share` | 整数 `value`、`total`，文字 `unit`、`part`、`whole`，可选余项名 `rest` | 部分占比介于 0 和 100% 时，总数不超过 120 优先 `units`，每点一件。大样本优先 `split`，两段都须至少 2 磅。极小占比、零和全部使用 `ratio` 保留分子和分母 |
| `flow` | 同上去掉 `rest`，另给 `parts`，如 `[["折叠桌",36],["置物架",12],["边几",6]]` | `ribbons` 保留输入顺序，最宽分支用强调色。2 至 5 项正整数合计等于 `value`，最细处不足 1 磅改用表格。需要比较比例时另列各组分母 |
| `photo` | `file` 为简报目录内的 PNG 或 JPEG 相对路径，`lines` 为 1 至 3 条短图注，每条最多 19 个汉字。可选 `anchor` 包含 0 至 1 的横纵两个裁切位置 | `plate` 配原生竖排和全高图，`spread` 用横幅与下方图注。默认比较保留面积。主体是否被裁掉仍须看导图 |

数量需满足 `0 ≤ value ≤ total ≤ 999999999` 且分母大于零。模板按 960 × 540 磅设计，使用微软雅黑、华文中宋、Arial 和 Consolas。换设备后核对字体、竖排和裁切。其他内容关系可以在工作区自建 `Page`，按 `retail.py` 的示例用 `text`、`block` 和 `path` 生成原生对象，再用 `render` 输出。保留原 Skill 源文件。
