"""Offline fidelity workflow regressions. Synthetic QA records only."""
import shutil
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from pptx import Presentation
from auto_deck import (compile_project, finish, initialize, qa_skeleton, read,
                       record_reference, status, write)
from check_reference_layout import check
from native_renderer import build, validate
from test_automation import fixture
from test_reference_layout import mapped_fixture


class WorkflowReview(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="slides-offline-review-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.task = self.root / "task"
        self.out = self.root / "build"

    def assemble(self):
        scene, reviews = mapped_fixture(self.source, photo=True)
        initialize(dict(
            title="回归测试", purpose="验证依赖变动", audience="开发者", style="测试样张",
            slides=[dict(id=1, title="测试", key_points=["测试"], visual_prompt="保留版式")],
        ), self.task)
        record_reference(self.task, 1, self.source / "references/one.png")
        state = read(self.task / "workflow.json")
        self.assertEqual(state["design_mode"], "fidelity")
        page = scene["pages"][0]
        page["reference"] = state["pages"][0]["reference"]["file"]
        page["elements"].append(dict(
            elementId="schedule", elementType="table", bounds=[40, 420, 400, 60],
            columnWidths=[0.5, 0.5], rowHeights=[1.0],
            rows=[[{"text": "时间"}, {"text": "09:30"}]],
        ))
        reviews["1"]["regions"].append(dict(
            id="schedule", kind="table", bounds=[40/960, 420/540, 400/960, 60/540],
            elementIds=["schedule"],
        ))
        shutil.copytree(self.source / "template", self.task / "template")
        shutil.copy2(self.source / "media/photo.png", self.task / "media/photo.png")
        write(self.task / "reference-review.json", reviews)
        write(self.task / "scene.json", scene)
        compile_project(self.task, self.out)
        self.assertEqual(status(self.task)["stage"], "rendering")
        return self.out / "deck.pptx"

    def create_test_receipt(self):
        # 沿用仓库单元测试的合成记录，只测试状态机。真实视觉验收另用 PowerPoint。
        deck = self.assemble()
        (self.out / "rendered").mkdir()
        shutil.copy2(self.source / "references/one.png", self.out / "rendered/01.png")
        qa_skeleton(self.task, self.out, renderer="synthetic unit fixture only")
        qa = read(self.out / "visual-qa.json")
        qa["pages"][0].update(result="pass", findings="模拟状态机输入，无真实播放器验收。")
        write(self.out / "visual-qa.json", qa)
        finish(self.task, self.out)
        self.assertEqual(status(self.task)["stage"], "complete")
        return deck

    def test_missing_delivery_invalidates_completion(self):
        deck = self.create_test_receipt()
        deck.rename(self.root / "moved.pptx")
        self.assertNotEqual(status(self.task)["stage"], "complete",
                            "最终 PPTX 已移走，状态仍为 complete")

    def test_changed_asset_invalidates_completion(self):
        deck = self.create_test_receipt()
        shutil.copy2(self.source / "references/one.png", self.task / "media/photo.png")
        self.assertFalse(check(self.task / "scene.json", pptx=deck)["ok"])
        self.assertNotEqual(status(self.task)["stage"], "complete",
                            "图片依赖变动已被区域检查检出，完成状态仍未失效")

    def test_intermediate_weight_without_named_instance(self):
        from fontTools.ttLib import TTFont
        from prepare_fonts import prepare
        target = self.root/'fonts'
        report = prepare([dict(family='Noto Sans SC',text='测试',weight=450)],target)
        with TTFont(target/next(iter(report['font_map'].values()))) as font:
            self.assertEqual(font['OS/2'].usWeightClass,450)
            self.assertNotIn('fvar',font)

    def test_system_font_only(self):
        scene = fixture(self.source)
        font = "Microsoft YaHei"
        path = self.source / "template/template.json"
        template = read(path)
        template["resources"]["fonts"] = {font: {"system_font": True}}
        template["typography"]["body"]["family"] = font
        write(path, template)
        scene["pages"][0]["elements"][0]["content"]["fontFamily"] = font
        write(self.source / "scene.json", scene)
        validate(scene, self.source)
        try:
            deck = build(self.source / "scene.json", self.out)
        except FileNotFoundError as exc:
            self.fail(f"全系统字体时没有创建输出目录，缺少 {Path(exc.filename).name}")
        self.assertEqual(Presentation(deck).slides[0].shapes[0].text_frame.paragraphs[0].runs[0].font.name, font)

    def test_changed_table_value_is_detected(self):
        deck = self.assemble()
        prs = Presentation(deck)
        table = next(s.table for s in prs.slides[0].shapes if s.has_table)
        self.assertEqual(table.cell(0, 1).text, "09:30")
        table.cell(0, 1).text = "19:30"
        changed = self.out / "table-changed.pptx"
        prs.save(changed)
        self.assertFalse(check(self.task / "scene.json", pptx=changed)["ok"],
                         "表格几何未变，但时间已改为 19:30，建议增加内容一致性校验")

    def test_control_changed_title_is_detected(self):
        deck = self.assemble()
        prs = Presentation(deck)
        prs.slides[0].shapes[0].text = "修改后的标题"
        changed = self.out / "title-changed.pptx"
        prs.save(changed)
        self.assertFalse(check(self.task / "scene.json", pptx=changed)["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
