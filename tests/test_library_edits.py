"""Round trips against the actual templates, package contents and visual diagnostics."""
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from PIL import Image
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from auto_deck import read, write
from check_content import content_errors
from edit_pptx import edit, inventory, sha, is_slot
from template_library import catalog, make
from visual_check import analyze


class TestLibrary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = TemporaryDirectory()
        cls.root = Path(cls.temp.name)
        cls.source = make('engineering-defense', cls.root/'sample')
        cls.pixel = make('qiheng-pixel', cls.root/'pixel', portable=True)
        Image.new('RGB',(120,240),'teal').save(cls.root/'photo.png')

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def apply(self, file, ops, output, source_hash=None):
        plan = dict(source_sha256=source_hash or sha(file),operations=ops)
        return edit(file,plan,self.root,self.root/output if output else None)

    def test_search_and_previews(self):
        for query, template in [('项目结项答辩','engineering-defense'),('社会实践','fieldwork-scrapbook'),
                                ('用启衡像素风','qiheng-pixel'), ('海洋项目申报','tide-field-notes'),
                                ('运动品牌商业路演','night-skate'), ('美术馆展览','celadon-gallery'),
                                ('家居电商经营复盘','retail-review')]:
            top = catalog(query)[0]
            self.assertEqual(top['id'],template)
            self.assertTrue(Path(top['preview']).is_file())
            self.assertTrue((ROOT/'references'/top['guide']).is_file())
        self.assertEqual(sum(len(e['layouts']) for e in catalog()),48)
        self.assertEqual(catalog('无关检索词'),[])
        self.assertEqual(catalog('night-skate 退货经营复盘')[0]['id'],'night-skate')

    def test_field_notes_reorder_and_replace_image(self):
        plan = self.root/'tide-plan.json'
        write(plan,dict(pages=[
            dict(layout='calendar',images={'现场安装概念':{'file':'photo.png'}},notes='现场'),
            dict(layout='decision'), dict(layout='budget')]))
        deck = make('tide-field-notes',self.root/'notes',plan)
        prs = Presentation(deck)
        self.assertEqual(len(prs.slides),3)
        self.assertEqual(prs.slides[0].notes_slide.notes_text_frame.text,'现场')
        shapes = {s.name:s for s in prs.slides[0].shapes}
        self.assertEqual(shapes['页号'].text, '01 / 03')
        self.assertEqual(shapes['现场安装概念'].image.blob,(self.root/'photo.png').read_bytes())
        self.assertTrue(any(s.has_table for s in prs.slides[1].shapes))
        self.assertTrue(any(s.has_chart for s in prs.slides[2].shapes))
        self.assertFalse((deck.parent/'media/site.jpg').exists())

    def test_duplicate_layout_independent_photo_caption_and_ids(self):
        plan = self.root/'plan.json'
        write(plan,dict(title='测试',pages=[
            dict(layout='prototype',images={'现场照片':{'file':'photo.png'}},text={'图片说明':'现场'}),
            dict(layout='prototype',text={'图片说明':'补图'})]))
        deck = make('engineering-defense',self.root/'custom',plan)
        pages = read(deck.parent/'scene.json')['pages']
        self.assertEqual([p['id'] for p in pages],[1,2])
        self.assertEqual([sum(is_slot(s) for s in slide.shapes) for slide in Presentation(deck).slides],[0,1])
        self.assertEqual([next(e for e in p['elements'] if e['elementId']=='图片说明')['content']['text']
                          for p in pages],['现场','补图'])
        self.assertEqual((deck.parent/'media/input-01-01.png').read_bytes(),(self.root/'photo.png').read_bytes())

    def test_slide_preservation_graph_and_cells(self):
        ops = [dict(op='point',page=1,name='用电对比',series=1,point=2,old=2.4,value=2.1),
               dict(op='cell',page=4,name='用电记录',row=3,column=4,old='2.4',value='2.1'),
               dict(op='text',page=5,name='因素1',old='天气差异',value='天气'),
               dict(op='bounds',page=5,name='因素1',bounds=[143,149,172,92])]
        self.assertTrue(self.apply(self.source,ops,None)['dry_run'])
        result = self.apply(self.source,ops,'edited.pptx')
        self.assertEqual(result['pages'],[1,4,5])
        new = self.root/'edited.pptx'
        with ZipFile(self.source) as before,ZipFile(new) as after:
            changed = {n for n in before.namelist() if before.read(n)!=after.read(n)}
            self.assertEqual(changed,{'ppt/slides/slide4.xml','ppt/slides/slide5.xml',
                'ppt/charts/chart1.xml','ppt/embeddings/Microsoft_Excel_Sheet1.xlsx'})
            with ZipFile(BytesIO(after.read('ppt/embeddings/Microsoft_Excel_Sheet1.xlsx'))) as workbook:
                self.assertIn(b'>2.1</',workbook.read('xl/worksheets/sheet1.xml'))
        scene = read(self.source.parent/'scene.json')
        errors = content_errors(scene,new)
        self.assertTrue(any('R3C4' in e for e in errors))
        self.assertTrue(any('series 1 y row 2' in e for e in errors))
        title = next(s for s in Presentation(new).slides[4].shapes if s.name=='因素1')
        self.assertEqual(title.text,'天气')
        self.assertAlmostEqual(title.left.pt,143)
        self.assertTrue(title.text_frame.paragraphs[0].runs[0].font.bold)
        self.assertEqual(sha(self.source),result['source_sha256'])

    def test_bad_plan_never_writes_and_cannot_overwrite(self):
        op = dict(op='text',page=5,name='因素1',old='天气差异',value='变化')
        for bad in [dict(old='旧稿'),dict(page=0),dict(name='不存在'),dict(op='unknown')]:
            with self.assertRaises(ValueError):
                self.apply(self.source,[op,dict(op,**bad)],'bad.pptx')
        with self.assertRaises(ValueError):
            self.apply(self.source,[op],'bad.pptx','stale')
        with self.assertRaises(ValueError):
            self.apply(self.source,[op],'sample/deck.pptx')
        self.assertFalse((self.root/'bad.pptx').exists())

    def test_fill_and_replace_shared_photo(self):
        self.assertEqual(sum(is_slot(s) for p in Presentation(self.pixel).slides for s in p.shapes),2)
        ops = [dict(op='picture',page=i,name=name,file='photo.png',fit='cover')
               for i,name in [(3,'论文图占位'),(4,'截图位')]]
        self.apply(self.pixel,ops,'filled.pptx')
        filled = self.root/'filled.pptx'
        self.apply(filled,[dict(ops[0],file='sample/template/references/preview.png')],'changed.pptx')
        prs = Presentation(self.root/'changed.pptx')
        first = next(s for s in prs.slides[2].shapes if s.name=='论文图占位')
        second = next(s for s in prs.slides[3].shapes if s.name=='截图位')
        self.assertNotEqual(first.image.blob,second.image.blob)
        self.assertEqual(second.image.blob,(self.root/'photo.png').read_bytes())
        self.assertTrue(second.crop_top>0)
        self.assertEqual(inventory(filled)['source_sha256'],sha(filled))
        with self.assertRaises(ValueError):
            self.apply(self.pixel,[dict(ops[0],file='../outside.png')],'outside.pptx')

    def test_visual_hints_and_bad_render_identity(self):
        moved = dict(op='bounds',page=5,name='因素1',bounds=[141,149,180,92])
        self.apply(self.source,[dict(moved,name='行动1')],'collision.pptx')
        report = analyze(self.root/'collision.pptx')
        self.assertIn('content_overlap',[f['code'] for f in report['pages'][4]['issues']])
        folder = self.root/'renders'
        folder.mkdir()
        write(folder/'render-report.json',dict(pptx_sha256='wrong',slides=[
            dict(index=1,overflow_candidates=[dict(shape='R1C1',text_width=13,text_height=15,bounds=[0,0,5,5])],
                 text_metrics=[dict(shape='标题',lines=2,last_line_chars=1)])]))
        report = analyze(self.source, folder)
        self.assertFalse(report['ok'])
        self.assertIn('another PPTX',str(report['errors']))
        self.assertEqual([f['code'] for f in report['pages'][0]['issues']],
                         ['text_overflow','single_character_line'])


if __name__=='__main__':
    unittest.main()
