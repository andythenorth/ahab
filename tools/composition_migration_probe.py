"""Compare indexed native production rasters against the supplied recovery base."""
import argparse
import hashlib
import json
import tempfile
from pathlib import Path
from PIL import Image
from src.composer import generate, HULLS, hull_input
from src.render_variants import task, DIRS
from ui.__main__ import overlay_options

CASES = ((2,'barge',80,631,0),(3,'barge',80,631,0),
         (2,'bulker',96,42,0),(2,'bulker',112,42,0),(3,'ropax',80,1024,0))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    rows=[]
    for generation,family,length,seed,ordinal in CASES:
        recipe=overlay_options(generate(generation,family,length,'auto',seed,ordinal,1),
            {'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
        spec,index=hull_input(next(h for h in HULLS if h['id']==recipe['hull_id']))
        hashes={}
        with tempfile.TemporaryDirectory() as folder:
            result=task((spec,index,[recipe],DIRS,folder))
            for record in result['records']:
                with Image.open(Path(folder)/record.get('pixel_hint_applied',record['file'])) as im:
                    hashes[record['heading']]={'pixels':hashlib.sha256(im.tobytes()).hexdigest(),
                        'palette':hashlib.sha256(bytes(im.getpalette())).hexdigest()}
        rows.append(dict(generation=generation,family=family,length=length,seed=seed,ordinal=ordinal,
            hull=recipe['hull_id'],hashes=hashes))
        print(generation,family,length,len(hashes),flush=True)
        args.output.write_text(json.dumps(rows,indent=2)+'\n')

if __name__=='__main__':main()
