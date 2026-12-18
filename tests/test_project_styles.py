"""Smoke-test three public templates and the style-specific editing paths."""
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image
from pptx import Presentation
from pptx.enum.chart import XL_DATA_LABEL_POSITION
from pptx.dml.color import RGBColor
from pptx.util import Pt

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from auto_deck import write
from template_library import make
from edit_pptx import edit, sha
from picture_fit import validate_fit
from visual_check import analyze, contrast_hint


class ProjectStyles(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def example(self, key, plan=None):
        path = None
        if plan:
            path = self.root/'plan.json'
            write(path,dict(pages=plan))
        source = make(key,self.root/'example',path)
        slides = Presentation(source).slides
        self.assertEqual(len(slides),len(plan) if plan else 6)
        self.assertTrue(all(p.has_notes_slide and p.notes_slide.notes_text_frame.text for p in slides))
        return source,slides

    def revise(self, source, op):
        dest = self.root/'revision.pptx'
        edit(source,dict(source_sha256=sha(source),operations=[op]),self.root,dest)
        return Presentation(dest).slides

    def test_change_vertical_title(self):
        source,_ = self.example('celadon-gallery')
        slides = self.revise(source,dict(page=1,name='主标题',op='text',old='青白之间',value='山水之间'))
        title = next(s for s in slides[0].shapes if s.name=='主标题')
        self.assertEqual(title.text,'山水之间')
        self.assertEqual(title.text_frame._txBody.bodyPr.get('vert'),'eaVert')

    def test_plan_and_edit_anchored_crop(self):
        Image.new('RGB',(240,360),'red').save(self.root/'portrait.png')
        source,slides = self.example('night-skate',[
            dict(layout='roles',images={'社群体验':dict(file='portrait.png',anchor=[.5,.25])})])
        pic = next(s for s in slides[0].shapes if s.name=='社群体验')
        self.assertAlmostEqual(pic.crop_bottom,3*pic.crop_top,places=4)
        Image.new('RGB',(320,400),'blue').save(self.root/'new.png')
        slides = self.revise(source,dict(page=1,name='社群体验',op='picture',
            file='new.png',fit='cover',anchor=[.5,0]))
        pic = next(s for s in slides[0].shapes if s.name=='社群体验')
        self.assertEqual(pic.crop_top,0)
        self.assertGreater(pic.crop_bottom,0)
        for value in [[-1,0],[True,.5],[0],[.1,1.1],[0,float('nan')]]:
            with self.assertRaises(ValueError):
                validate_fit(dict(mode='cover',anchor=value))
        with self.assertRaises(ValueError):
            validate_fit(dict(mode='contain',anchor=[0,0]))

    def test_chart_color_and_label_after_point_edit(self):
        source,_ = self.example('retail-review')
        slides = self.revise(source,dict(op='point',page=2,name='月度退货率',
                                          series=1,point=6,old=.1,value=.09))
        chart = next(s.chart for s in slides[1].shapes if s.has_chart)
        self.assertAlmostEqual(chart.series[0].values[-1],.09)
        self.assertEqual(str(chart.series[0].format.line.color.rgb),'BC1648')
        self.assertEqual(chart.plots[0].data_labels.position,XL_DATA_LABEL_POSITION.ABOVE)

    def test_repeated_position_is_advisory(self):
        _,slides = self.example('night-skate',[dict(layout='offer')]*3)
        path = self.root/'example/deck.pptx'
        self.assertEqual(len(slides),3)
        report = analyze(path)
        self.assertTrue(report['ok'])
        self.assertIn('repeated_placement',{v['code'] for v in report['pages'][2]['issues']})

    def test_local_contrast_with_explicit_rgb(self):
        prs = Presentation()
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        shape = slide.shapes.add_textbox(Pt(20),Pt(20),Pt(100),Pt(80))
        shape.text = '小标题'
        run = shape.text_frame.paragraphs[0].runs[0]
        metric = dict(text_left=20,text_top=20,text_width=80,text_height=20)
        im = Image.new('RGB',(160,100),'white')
        self.assertIsNone(contrast_hint(im,im.size,metric,[run]))
        run.font.color.rgb = RGBColor(215,215,215)
        self.assertLess(contrast_hint(im,im.size,metric,[run]),2.6)
        run.font.color.rgb = RGBColor(0,0,0)
        self.assertAlmostEqual(contrast_hint(im,im.size,metric,[run]),21)


    def test_dense_text_uses_confirmed_background_only(self):
        prs = Presentation()
        s = prs.slides.add_slide(prs.slide_layouts[6]).shapes.add_textbox(Pt(20),Pt(20),Pt(95),Pt(18))
        s.text = '栏目'
        run = s.text_frame.paragraphs[0].runs[0]
        metric = dict(text_left=20,text_top=20,text_width=95,text_height=18)
        run.font.color.rgb = RGBColor(212,229,222)
        im = Image.new('RGB',(160,100),(20,46,63))
        # Bold strokes plus antialiased edges cover 60% of the sampling grid.
        for i in range(19):
            for j in range(9):
                if i%5>=2:
                    im.putpixel((22+5*i,21+2*j), (149+i,166+i,166+i))
        self.assertGreater(contrast_hint(im,im.size,metric,[run]),9)
        run.font.color.rgb = RGBColor(64,91,103)
        self.assertLess(contrast_hint(im,im.size,metric,[run]),2.6)
        # The neighboring panel must not stand in for a different local fill.
        im.paste((75,90,105),(20,20,115,38))
        self.assertLess(contrast_hint(im,im.size,metric,[run]),1.2)


if __name__=='__main__':
    unittest.main()
