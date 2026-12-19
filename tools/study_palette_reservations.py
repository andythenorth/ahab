"""Compare the actual previous and proposed funnel shaders on genuine native hits."""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
from src.composition import specimens, materials
from src.house_design import structure_shader as shader
from src.house_design.material_profiles import FUNNEL_RESERVED, HOUSE_ROOF_RESERVED
from src.palette import load_palette
from src.hull import DIRECTIONS
from unittest.mock import patch

def study(dest):
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
    palette=load_palette();sheet=Image.new('RGB',(700,590),'#c4c4c4');d=ImageDraw.Draw(sheet)
    d.text((12,10),'Ahab | Funnel palette study | 8x native',fill='black')
    d.text((145,33),'Previous 180-184 (excluding 183)',fill='black');d.text((420,33),'Candidate 162-165',fill='black')
    for i,(r,h) in enumerate(((1.5,5),(2.5,10),(3.5,13))):
        part=specimens.get('specimen.funnel').scene()[0];part=dict(part,cylinder=[11,0,0,r,h]);d.text((8,65+i*153),f'{r*2:g} x {h:g}',fill='black')
        for hd in DIRECTIONS:
            hits=specimens.trace_scene([part],hd)
            for j,ramp in enumerate(((180,181,182,184),(162,163,164,165))):
                p=np.zeros_like(hits.ids,np.uint8);roles=p.copy()
                with patch.object(shader,'FUNNEL_LIVERY',ramp):
                    shader.canonical_funnel(p,hits.visible,hits.normals,hits.world[...,2],part['cylinder'],hd,roles=roles)
                assert set(p[roles==1]).issubset(ramp)
                assert not np.any(np.isin(p, ramp)&(roles!=1))
                im=Image.fromarray(p,'P');im.putpalette(palette);im.save(dest/f'{i}-{hd}-{j}.png',transparency=0)
                if hd in ('E','SW'):
                    im.info['transparency']=0;im=im.convert('RGBA');im=im.crop(im.getbbox());im=im.resize((im.width*8,im.height*8),Image.Resampling.NEAREST)
                    x=145+j*275+('E','SW').index(hd)*115;y=55+i*153
                    sheet.paste(im,(x,y),im)
    for j,indices in enumerate((HOUSE_ROOF_RESERVED,FUNNEL_RESERVED)):
        d.text((8,522+j*30),('Roof reserve','Funnel reserve')[j],fill='black')
        for k,idx in enumerate(indices):
            x=145+k*65;y=518+j*30;d.rectangle((x,y,x+28,y+22),fill=tuple(palette[idx*3:idx*3+3]));d.text((x+31,y+5),str(idx),fill='black')
    sheet.save(dest/'funnel-palette-atlas.png')
if __name__=='__main__':
    import sys
    study(sys.argv[1])
