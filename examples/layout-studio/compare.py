"""Rebuild the six-page comparison using the existing, fictional gallery asset."""
import argparse
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from layout_studio import compose, write


def compare(output):
    brief = json.loads((HERE/'share.json').read_text('utf8'))
    brief['title'] = '同一份材料的六种构图'
    brief['pages'].append(dict(kind='photo',section='展厅手记',title='光落在器物之间',
        lines=['展台错开，每次只靠近一只碗。','先看碗沿，再看投在墙上的光。'],
        source='展厅概念图，非实景',notes='在展台之间留出视线，换一个角度再看器形与光线。',
        file='gallery.jpg',anchor=[.98,.56]))
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copyfile(ROOT/'assets/templates/celadon-gallery/media/gallery.jpg',root/'gallery.jpg')
        write(root/'brief.json',brief)
        return compose(root/'brief.json',output,explore=True)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--output-dir',type=Path,required=True)
    print(compare(cli.parse_args().output_dir))
