# 模板库与快速制作

在工作区运行以下命令。`python` 使用预检通过的解释器，`scripts` 指向 Skill 安装目录。`list` 返回预览路径、指南、关键词命中项、内容密度、放映建议、版本及可选页型。不带查询时列出全部模板，带查询时只显示匹配项。明确指定模板 ID 时优先。返回空列表时重试更短的用途词，仍不匹配就按内容定制。

```powershell
python scripts/template_library.py list --query "科研项目结项答辩"
python scripts/template_library.py build night-skate --output-dir output/night
python scripts/template_library.py build celadon-gallery --output-dir output/gallery
python scripts/template_library.py build retail-review --output-dir output/review
python scripts/template_library.py build tide-field-notes --output-dir output/tide
python scripts/template_library.py build engineering-defense --output-dir output/sample
python scripts/template_library.py build qiheng-pixel --portable-fonts --output-dir output/pixel
python scripts/template_library.py build fieldwork-scrapbook --output-dir output/paper
```

| 模板 | 适用内容 | 可替换图片或占位框 |
|---|---|---|
| [运动路演](night-skate.md) | 场地合作、体验票、活动节奏与保本测算，6 种页型 | 3 幅独立概念图，支持偏移裁切 |
| [青瓷小展](celadon-gallery.md) | 策展主题、材料、制作和空间，6 种页型 | 4 幅概念图，展名为原生竖排 |
| [经营复盘](retail-review.md) | 趋势、原因、试验提案，6 种页型 | 不使用配图，内置原生图表、表格与可编辑示意图 |
| [潮尺立项](tide-field-notes.md) | 现场问题、结构分解、决策演算、验证和预算，共 10 种页型 | 6 幅独立概念图，如 cover 的「岸基相机」 |
| [科研答辩](research-engineering-defense.md) | 方法、对照实验、证据和局限，共 5 种页型 | prototype 的「现场照片」 |
| [启衡像素](qiheng-pixel.md) | 系统架构、调研、调度与实测，共 6 种页型 | paper 的「论文图占位」和 evidence 的「截图位」 |
| [访谈剪贴簿](fieldwork-scrapbook.md) | 时间线、采访、前后变化和实地照片，共 9 种页型 | 各页「照片1」「照片2」等，共 25 个位置 |

## 按需选页

先生成样片，读 `scene.json` 的 `layout` 与 `elementId`。由 Codex 写计划，不要求用户填写 JSON。下面用两页演示指定顺序和字段，保留了虚构示例文案供试跑。计划中每页从同一模板独立复制，允许重复页型。省略的对象沿用样例。用于正式项目时逐项检查全部样例数据、图例、结论、来源和备注。需要移除对象或改变表格维度时直接调整场景并重新编译。

```json
{
  "title": "照明实验方法示例",
  "pages": [
    {"layout":"method","text":{"主标题":"照度变化怎样控制两组灯具","栏目":"控制方法示例"}},
    {"layout":"limitations","text":{"主标题":"复测前先排查三个因素"}}
  ]
}
```

```powershell
python scripts/template_library.py build engineering-defense --plan plan.json --output-dir output/draft
```

- 每页支持 `notes` 和 `text`。替换按对象名称进行，可在第一次生成后查看场景获取全部名称。
- 图片文件放到计划所在目录或其子目录。用 `"images":{"现场照片":{"file":"photos/test.jpg","fit":"contain"}}` 按名称批量填充。占位框默认完整保留，新图替换已有图片时继承原裁切模式。需要铺满时用 `cover`。可用 `"images":{"社群体验":{"file":"photos/team.jpg","fit":"cover","anchor":[0.5,0.3]}}` 把裁切窗口向上移动。`anchor` 表示多余宽高从左、上裁掉的比例，取值 0 至 1，默认居中。替换已有图片时沿用原图的偏移设置，换图后重新看图。保留照片位的旋转和叠放顺序。填入后同步修改图注。
- 同尺寸表格用 `"tables":{"用电记录":[["控制方式","教学日","总量 / kWh","日均 / kWh"],["固定亮度",10,32,3.2],["分区调光",10,24,2.4]]}`。
- 原生图表用 `"charts":{"用电对比":{"rows":[["固定亮度",3.2],["分区调光",2.4]],"dataSource":{"status":"demo","label":"模拟实验"}}}`。核对轴范围、单位和系列长度。确认真实数据来源后才使用 `verified`。
- 正式演示请检查 `scene.json` 的数值、表头、单位、页码和备注，换稿后核对衍生百分比。图片和图表是独立对象，相关正文需同步修改。

### 检查样例残留

使用 `--plan` 时，输出目录会包含 `sample-review.json`。检查 `title_inherited` 和各页未变化的文案、示意图、备注、空照片位、表格及图表单元格。`R2C2` 表示数据第 2 行第 2 列，图表行号从 `data.rows` 开始，不含列名。报告自动排除重排后的页号。

清单保留通用标签和有意复用的相同值，按新资料判断是否合理。它按对象或单元格做相等比较，不会核实新数字是否正确。比如改过图表的实验费用，仍应检查总预算、分项金额、备注和申报书是否一致。

导出后按[实际验收](verification.md)检查。默认样片和计划生成都通过原生编译器，附加素材由用户或 Codex 在工作区准备。`--portable-fonts` 仅影响启衡模板，改用目录内的开源字体。系统字体和子集字体都应在交付设备上复查。
