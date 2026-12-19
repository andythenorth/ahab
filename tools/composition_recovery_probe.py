import json, hashlib, tempfile, sys
from pathlib import Path
from PIL import Image
from src.composer import generate, HULLS, hull_input
from src.render_variants import task
from ui.__main__ import overlay_options
cases = [('gcv',112,'auto',19,0),('bulker',64,'auto',42,0),('bulker',96,'auto',42,0),('pax',80,'auto',42,0),('mail',80,'auto',42,0),('packet',112,'auto',42,0),('reefer',112,'auto',42,0)]
results=[]
for family,length,hull,seed,ordinal in cases:
    recipe=overlay_options(generate(2,family,length,hull,seed,ordinal,1),{'overlays':dict(hatches=True,gear=True,masts=True),'deck_colour':'warm'})
    spec,idx=hull_input(next(h for h in HULLS if h['id']==recipe['hull_id']))
    with tempfile.TemporaryDirectory() as d:
        result=task((spec,idx,[recipe],['E','SW'],d))
        hashes={}
        for record in result['records']:
            with Image.open(Path(d)/record.get('pixel_hint_applied',record['file'])) as im:
                hashes[record['heading']]={'pixels':hashlib.sha256(im.tobytes()).hexdigest(),'palette':hashlib.sha256(bytes(im.getpalette())).hexdigest()}
    results.append(dict(family=family,length=length,hull=recipe['hull_id'],seed=seed,ordinal=ordinal,hashes=hashes))
Path(sys.argv[1]).write_text(json.dumps(results,indent=2)+'\n')
