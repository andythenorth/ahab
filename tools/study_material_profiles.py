"""Render the six canonical materials on standard Ahab specimens."""
import argparse
from pathlib import Path
from src.composition import materials
from src.composition.laboratory import material_examples
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path);a=p.parse_args()
    for m in materials.definitions():
        print(m.id,list(material_examples(m,a.output)))
