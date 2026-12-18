"""Geometry, data integrity, editable objects and replay of original compositions."""
import json
from pathlib import Path
import runpy
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT/'examples/layout-studio'
sys.path.insert(0,str(ROOT/'scripts'))
from layout_studio import choice, compose, create, flow, grid_size, percent, share


class Studio(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root/'input.json'
        self.spec = json.loads((EXAMPLE/'share.json').read_text('utf8'))
        self.a,self.b = self.spec['pages']

    def save(self):
        self.source.write_text(json.dumps(self.spec,ensure_ascii=False),encoding='utf8')

    def test_auto_honors_counts_and_precision(self):
        for n,d,layout in [(1,2,'units'),(17,37,'units'),(59,120,'units'),(120,121,'split'),
                           (1,30000,'ratio'),(0,2,'ratio'),(5,5,'ratio')]:
            self.assertEqual(choice(dict(self.a,value=n,total=d)),[layout])
        self.assertEqual([percent(n,30000) for n in (0,1,22500,29999,30000)],
                         ['0%','<0.1%','75%','>99.9%','100%'])
        for n,d in [(0,0),(5,4),(-1,9),(True,50),(3.1,10),(3,10**9)]:
            with self.assertRaises(ValueError):
                choice(dict(self.a,value=n,total=d))
        with self.assertRaises(ValueError):
            choice(dict(self.a,total=500,layout='units'))

    def test_grid_no_rounding_or_clipping(self):
        self.assertEqual(grid_size(54,72),(12,6))
        for d in range(2,121):
            n = max(1,d//3)
            p = share(dict(self.a,value=n,total=d),'units')
            dots = [e for e in p.elements if e['elementId'].startswith('计数') and e['elementType']=='shape']
            self.assertEqual(len(dots),d)
            self.assertEqual(sum(x['fill']==p.fill('coral') for x in dots),n)
            self.assertEqual(len({tuple(x['bounds']) for x in dots}),d)
            for dot in dots:
                x,y,w,h = dot['bounds']
                self.assertTrue(x>=44 and x+w<=535 and y>=146 and y+h<=406)

    def test_ribbons_conserve_width_and_separate_labels(self):
        for values in [[1,1,1,1,176],[176,1,1,1,1],[1,60,1,1,117],[22,158],[60,60,60]]:
            rows = [[str(k),v] for k,v in enumerate(values)]
            p = flow(dict(self.b,parts=rows,value=180,total=200))
            ends = [e for e in p.elements if e['elementId'].startswith('末端')]
            self.assertAlmostEqual(sum(e['bounds'][3] for e in ends),184,places=3)
            self.assertEqual(ends[values.index(max(values))]['fill'],p.fill('coral'))
            centers = []
            for e,v in zip(ends,values):
                x,y,w,h = e['bounds']
                self.assertAlmostEqual(h,184*v/180,places=3)
                centers.append(y+h/2)
            self.assertTrue(all(b-a>=39.99 for a,b in zip(centers,centers[1:])))

    def test_invalid_input_rejected_before_output(self):
        for parts in [[['A',54]],[['A',1],['B',1]],[['A',0],['B',54]],
                      [['A',30],['A',24]],[['A',1],['B',999]]]:
            with self.assertRaises(ValueError):
                flow(dict(self.b,parts=parts,value=sum(v for _,v in parts) if parts[-1][1]==999 else 54,total=1000))
        for page in [None,dict(self.a,vale=2),dict(self.a,title='字'*32),dict(self.a,unit=' ')]:
            with self.assertRaises(ValueError):
                create(dict(self.spec,pages=[page]),self.root,self.root)

    def test_explore_pick_and_replay(self):
        self.save()
        path = compose(self.source,self.root/'draft',True)
        self.assertEqual(len(Presentation(path).slides),4)
        self.assertEqual([p['layout'] for p in json.loads((path.parent/'variants.json').read_text('utf8'))['pages']],
                         ['units','split','ratio','ribbons'])
        for bad in ([1],[0,4],[2,3],[1,1],[4,1],[2,5]):
            with self.assertRaises(ValueError):
                compose(self.source,self.root/'unused',picks=bad)
        self.assertFalse((self.root/'unused').exists())
        picked = compose(path.parent/'brief.json',self.root/'picked',picks=[2,4])
        brief = picked.parent/'brief.json'
        self.assertEqual([p['layout'] for p in json.loads(brief.read_text('utf8'))['pages']],['split','ribbons'])
        self.assertEqual(len(Presentation(picked).slides),2)
        replay = compose(brief,self.root/'final')
        self.assertEqual((replay.parent/'scene.json').read_bytes(),(picked.parent/'scene.json').read_bytes())
        with self.assertRaises(ValueError):
            compose(self.source,self.root/'draft')

    def test_photo_preserves_independent_asset_and_can_move(self):
        photo = dict(kind='photo',title='光与器物',lines=['展台留白'],source='概念图',
                     section='手记',notes='测试',file='gallery.jpg',anchor=[.9,.6])
        self.spec['pages'] = [photo,dict(photo,lines=['近处','远处'])]
        shutil.copyfile(ROOT/'assets/templates/celadon-gallery/media/gallery.jpg',self.root/'gallery.jpg')
        self.save()
        path = compose(self.source,self.root/'draft',True)
        slides = Presentation(path).slides
        self.assertEqual(len(slides),4)
        for slide in slides:
            self.assertEqual(sum(s.shape_type==MSO_SHAPE_TYPE.PICTURE for s in slide.shapes),1)
        self.assertEqual(len(list((path.parent/'media').glob('*.jpg'))),1)
        shutil.copytree(path.parent,self.root/'moved')
        (self.root/'gallery.jpg').unlink()
        final = compose(self.root/'moved/brief.json',self.root/'picked',picks=[1,4])
        self.assertEqual(len(Presentation(final).slides),2)

    def test_photo_validation_and_auto_crop(self):
        photo = dict(kind='photo',title='测试',lines=['说明'],source='测试',section='展览',notes='备注',file='a.png')
        for size,layout in [((100,150),'plate'),((300,100),'spread')]:
            Image.new('RGB',size).save(self.root/'a.png')
            _,log = create(dict(self.spec,pages=[photo]),self.root,self.root)
            self.assertEqual(log[0]['layout'],layout)
        for fields in [dict(file='../a.png'),dict(anchor=[1,2]),dict(anchor=True),dict(lines=['字'*20])]:
            with self.assertRaises(ValueError):
                create(dict(self.spec,pages=[dict(photo,**fields)]),self.root,self.root)

    def test_retail_editability(self):
        case = runpy.run_path(str(EXAMPLE/'retail.py'))
        pptx = case['create'](self.root/'case')
        slides = Presentation(pptx).slides
        self.assertEqual(len(slides),8)
        self.assertTrue(all(s.has_notes_slide for s in slides))
        self.assertTrue(any(s.has_chart for s in slides[1].shapes))
        self.assertTrue(any(s.has_table for s in slides[7].shapes))
        self.assertIn('桌面顶',[s.name for s in slides[0].shapes])
        self.assertFalse(any(s.shape_type==MSO_SHAPE_TYPE.PICTURE for p in slides for s in p.shapes))


if __name__=='__main__':
    unittest.main()
