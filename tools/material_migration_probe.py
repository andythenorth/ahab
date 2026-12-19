"""Compare material-only migration across pristine/current Ahab trees.
Run with python -m tools.material_migration_probe output.json in each tree.
"""
import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image
from src.composer import generate,HULLS,hull_input
from src.render_variants import task,DIRS
from ui.__main__ import overlay_options

CASES=((2,'pax',80,42,0),(2,'mail',80,42,0),(2,'gcv',112,19,0),
       (2,'bulker',64,42,0),(2,'bulker',112,42,0),(2,'packet',112,42,0),
       (2,'reefer',112,42,0),(3,'gcv',112,42,0),
       (3,'roro',96,42,0),(3,'pax',96,42,0),(4,'gcv',112,42,0))

def run(case):
    g,f,n,seed,i=case
    r=overlay_options(generate(g,f,n,'auto',seed,i,1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
    spec,idx=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
    with TemporaryDirectory() as folder:
        result=task((spec,idx,[r],DIRS,folder)); hashes={}
        for row in result['records']:
            with Image.open(Path(folder)/row.get('pixel_hint_applied',row['file'])) as im:
                hashes[row['heading']]={'pixels':hashlib.sha256(im.tobytes()).hexdigest(),'palette':hashlib.sha256(bytes(im.getpalette())).hexdigest()}
    assert set(hashes)==set(DIRS)
    return dict(case=case,hull=r['hull_id'],hashes=hashes)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);p.add_argument('--workers',type=int,default=2);a=p.parse_args()
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        rows=list(pool.map(run,CASES))
    a.output.write_text(json.dumps(rows,indent=2)+'\n')

if __name__=='__main__':main()
