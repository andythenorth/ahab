"""Exercise interim frozen trawlers through the actual Studio spawn-pool/export path.

Run from the app root: python -m tools.validate_frozen_trawlers
"""
import tempfile
import time
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from PIL import Image
from src.composer import compatible, generate, hull_input
from src.sheets import ORDER
from src.paths import APP_ROOT
from ui import __main__ as studio

SIZES = (44, 64, 80, 96)
NOTCH = 'fishing-g2-80a-side-fishing-notch'


def wait(job):
    deadline = time.monotonic() + 240
    while time.monotonic() < deadline:
        state = studio.JOBS[job]
        if state['status'] == 'complete':
            assert state['done'] == state['total']
            return state
        if state['status'] == 'error':
            raise RuntimeError(state['error'])
        time.sleep(.1)
    raise TimeoutError(job)


def recipe(n, i, *, notch=False, grey=False, hints=True):
    r = generate(2, 'trawler', n, NOTCH if notch else 'auto', 19, i)
    return studio.overlay_options(r, dict(overlays=dict(hatches=True, gear=True, masts=True),
                                          pixel_hints=hints, deck_colour='grey' if grey else 'warm'))


def check_base(item):
    r = item['recipe']; folder = APP_ROOT/'vocabulary/hulls'/r['hull_id']
    for heading, url in item['images'].items():
        comp = studio.RUNS/url[6:]
        base = comp.with_name(f'{heading}-base.png')
        original = np.asarray(Image.open(folder/f'{heading}.png'))
        pixels = np.asarray(Image.open(base))
        if r['deck_colour'] == 'warm':
            assert np.array_equal(original,pixels), (r['id'],heading)
        else:
            lut = np.arange(256,dtype=np.uint8)
            lut[[33,34,35,36,105,107,109,110]] = [5,6,7,8,5,7,9,11]
            assert np.array_equal(lut[original],pixels)
        assert np.array_equal(original!=0,pixels!=0)


def main():
    for n in SIZES:
        active = [h for h in compatible(2,'trawler',n) if h.get('auto_eligible',True)]
        assert len(active)==1 and active[0].get('study_family')=='T136-frozen'
        hull_input(active[0])
        for i in range(8):
            assert generate(2,'trawler',n,'archetype:fishing-round',19,i)['hull_id']==active[0]['id']
    assert not compatible(2,'trawler',112) and not compatible(2,'trawler',128)
    with tempfile.TemporaryDirectory(prefix='ahab-trawlers-') as work:
        studio.RUNS=Path(work);studio.WORKERS=4;studio.BATCH_SIZE=2
        try:
            rs=[recipe(n,i,hints=i%2==0,grey=i%2==1) for n in SIZES for i in range(4)]
            state=wait(studio.start_job(rs,studio.PREVIEW_HEADINGS))
            for item in state['items']:check_base(item)
            print('PASS 16 normal Studio candidates, 32 preview rasters',flush=True)
            rs=[recipe(n,i,hints=i==0,grey=i==1) for n in SIZES for i in (0,1)]
            rs.append(recipe(80,2,notch=True,grey=True))
            state=wait(studio.start_job(rs,list(ORDER),export=True))
            for item in state['items']:check_base(item)
            with ZipFile(studio.RUNS/state['download'][6:]) as z:
                assert z.testzip() is None
                assert sum(n.startswith('production/') and n.endswith('.png') and not n.endswith('/sheet.png') for n in z.namelist())==72
            print('PASS 9 exported candidates, 72 full-heading rasters, ZIP and layer assertions',flush=True)
            r=studio.overlay_options(generate(3,'trawler',80,'auto',19,0),dict(overlays=dict(hatches=True,gear=True,masts=True),pixel_hints=True))
            wait(studio.start_job([r],list(ORDER)))
            print('PASS Gen 3 fishing smoke render (8 headings)',flush=True)
        finally:
            if studio.POOL is not None:studio.POOL.shutdown(cancel_futures=True)

if __name__=='__main__':main()
