"""Regressions for speaker notes, inherited examples and rendered comparisons."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from PIL import Image
from pptx import Presentation

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from auto_deck import read, write
from edit_pptx import edit, inventory, sha
from template_library import make
from visual_check import analyze, compare_renders


class DeliveryReview(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        prs = Presentation()
        for i in range(2):
            slide = prs.slides.add_slide(prs.slide_layouts[6])
            slide.notes_slide.notes_text_frame.text = f'说明 {i+1} 组'
        self.file = self.root/'notes.pptx'
        prs.save(self.file)
        self.output = self.root/'patched.pptx'
        self.patch = dict(source_sha256=sha(self.file),operations=[
            dict(page=2,op='notes',old='2 组',value='5 组')])

    def test_notes_edit_preserves_visible_parts(self):
        report = edit(self.file,self.patch,self.root,self.output)
        self.assertEqual(report['visible_pages'],[])
        self.assertEqual(report['pages'],[2])
        self.assertEqual(inventory(self.output)['pages'][1]['notes'],'说明 5 组')
        with ZipFile(self.file) as old, ZipFile(self.output) as new:
            self.assertEqual(set(old.namelist()),set(new.namelist()))
            self.assertEqual([k for k in old.namelist() if old.read(k)!=new.read(k)],
                             ['ppt/notesSlides/notesSlide2.xml'])

    def test_missing_and_stale_notes_rejected(self):
        for change in [dict(old='不存在'),dict(id=1)]:
            plan = dict(self.patch,operations=[dict(self.patch['operations'][0],**change)])
            with self.assertRaises(ValueError):
                edit(self.file,plan,self.root,self.output)
        prs = Presentation()
        prs.slides.add_slide(prs.slide_layouts[6])
        prs.save(self.file)
        op = dict(self.patch['operations'][0],page=1)
        with self.assertRaises(ValueError):
            edit(self.file,dict(source_sha256=sha(self.file),operations=[op]),self.root,self.output)
        self.assertFalse(self.output.exists())

    def test_inherited_example_and_partial_chart(self):
        plan = self.root/'plan.json'
        write(plan,dict(title='新方案',pages=[
            dict(layout='calendar',notes='按新计划实施'),
            dict(layout='budget',charts={'经费分组':dict(
                rows=[['两套终端',8800],['实验验证',5800],['运行与耗材',3600]],
                dataSource=dict(status='demo',label='示例'))})]))
        deck = make('tide-field-notes',self.root/'custom',plan)
        review = read(deck.parent/'sample-review.json')
        self.assertFalse(review['title_inherited'])
        first,second = [p['items'] for p in review['pages']]
        self.assertNotIn('notes',{v['kind'] for v in first})
        self.assertIn('image',{v['kind'] for v in first})
        self.assertIn('notes',{v['kind'] for v in second})
        self.assertNotIn('页号',{v.get('object') for v in first})
        unchanged = next(v['unchanged_cells'] for v in second if v['kind']=='chart')
        self.assertIn('R1C2',unchanged)
        self.assertNotIn('R2C2',unchanged)

    def renders(self, path, pptx, changed=False):
        # Synthetic test images exercise identity checks only.
        path.mkdir()
        entries = []
        for i in (1,2):
            file = path/f'{i:02}.png'
            img = Image.new('RGB',(160,120),'white')
            differ = changed and i == 2
            img.putpixel((5,4),(0,153 if differ else 0,0))
            img.save(file)
            metric = dict(shape='数值',lines=1,text_width=58 if differ else 40,text_height=14)
            entries.append(dict(index=i,file=file.name,png_sha256=sha(file),text_metrics=[metric]))
        write(path/'render-report.json',dict(slides=entries,pptx_sha256=sha(pptx),
              renderer='unit fixture',version='1',width=160,height=120))

    def test_unrequested_render_change_and_wrong_baseline(self):
        changes = edit(self.file,self.patch,self.root,self.output)
        old, new = self.root/'old', self.root/'new'
        self.renders(old,self.file)
        self.renders(new,self.output,True)
        report = compare_renders(analyze(self.output,new),new,old,changes)
        self.assertFalse(report['ok'])
        self.assertEqual(report['comparison']['unexpected_pages'],[2])
        self.assertIn('text_metrics_changed',{v['code'] for v in report['pages'][1]['issues']})
        with self.assertRaises(ValueError):
            compare_renders(analyze(self.output,new),new,old,dict(changes,source_sha256='stale'))
        (old/'02.png').write_bytes((new/'02.png').read_bytes())
        with self.assertRaises(ValueError):
            compare_renders(analyze(self.output,new),new,old,changes)

    def test_expected_render_change_and_duplicate_page_number(self):
        old, new = self.root/'old', self.root/'new'
        self.renders(old,self.file)
        self.renders(new,self.file,True)
        result = compare_renders(analyze(self.file,new),new,old)
        self.assertTrue(result['ok'])
        self.assertEqual(result['review_pages'],[2])
        path = new/'render-report.json'
        report = read(path)
        report['slides'][1]['index'] = 1
        write(path,report)
        self.assertFalse(analyze(self.file,new)['ok'])


if __name__=='__main__':
    unittest.main()
