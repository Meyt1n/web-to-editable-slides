# 直接修改已有 PPTX

用户让改几处内容时，以最新保存的 PPTX 为准，先盘点、再预演、最后另存。对象编号在页内唯一。所有页码、行列、系列和数据点均从 1 开始。脚本读取当前文件，不重建未指定页面。

```powershell
python scripts/edit_pptx.py current.pptx --report objects.json
python scripts/edit_pptx.py current.pptx --plan patch.json
python scripts/edit_pptx.py current.pptx --plan patch.json --output revised.pptx --report changes.json
```

Codex 从 `objects.json` 读取最新 `source_sha256`，定位指定页中的 `id` 或唯一对象名，核实原值后生成计划。下方是几种相互独立的操作示意，按当前任务选用，不要顺带修改其他对象。文件路径相对计划所在目录。

```json
{
  "source_sha256":"从最新盘点复制",
  "operations":[
    {"page":9,"op":"notes","old":"申请 18,000 元","value":"申请 18,200 元"},
    {"page":5,"name":"因素1","op":"text","old":"天气差异","value":"天气变化"},
    {"page":4,"name":"用电记录","op":"cell","row":3,"column":4,"old":"2.4","value":"2.50"},
    {"page":1,"name":"用电对比","op":"point","series":1,"point":2,"old":2.4,"value":2.5},
    {"page":3,"name":"现场照片","op":"picture","file":"photos/setup.png","fit":"contain"},
    {"page":5,"name":"因素1","op":"bounds","bounds":[141,149,176,92]}
  ]
}
```

- 文件摘要或文字原值不匹配时重新盘点并跟用户新稿对照。对象名重复时选 ID。没有 `--output` 时只预演。目标已存在、任一操作冲突或越界时不写成品。
- `notes` 按页替换已有讲者备注，不需要对象名。盘点时从 `pages[].notes` 读取原文。只改备注时 `visible_pages` 应为空，投影画面应逐页一致。没有备注正文、备注被多页共享时不自动改写。
- `notes`、`text` 和 `cell` 只替换一个文字运行内唯一出现的原文，保留周围字形和格式。跨运行或复杂换行请在原稿副本中精细编辑，不能把多种格式展平成单一文本。缺字、字段、分组内对象、复杂 SmartArt 需另行检查。子集字体遇到新字可能回退。
- `bounds` 为未旋转的左、上、宽、高，单位 pt。可移动或缩放对象。改变表格和图片尺寸后检查内部行高与宽高比。
- `picture` 填入原生图片位或替换嵌入 PNG/JPEG。默认 `contain` 完整保留，`cover` 默认居中裁切，也可添加 `"anchor":[0.5,0.3]`，减少从上方裁去的画面。旧图片可能还在媒体包中，由其他对象共享。改图不具备隐私清除功能。
- `point` 支持独立内嵌工作簿中单张 Sheet1 的纵向数值列，修改图表缓存及对应单元格。共享图表、链接工作簿、公式、复杂分区和增删系列不在范围内。相关结论、表格、单位及注释由 Codex 对照来源一并核查；超出授权范围的关联变化单列提示。
- 执行后检查 `parts`、`pages`、`visible_pages` 与实际文件，核对动画对象、字号、截图比例。使用[导图与视觉检查](verification.md)对照改前改后。局改输出含单独 PPTX 与修改记录。保留原稿、计划和替换素材可回放改动；已有 PPTD/scene 不会自动更新，不要把旧源工程标成新稿。
