"""Pre-release revision of unapproved specialist hulls. Earlier releases are untouched."""
from build_special_hulls import HULLROOT,build
from concurrent.futures import ProcessPoolExecutor
import json

def main():
 cat=HULLROOT/'catalog.json';hs=json.loads(cat.read_text());jobs=[]
 for h in hs:
  if h['id'].startswith('trawler-'):
   g,n=h['generation'],h['length_px'];parent=next(x for x in hs if x['id']==f'coastal-g{g}-{n}-v1');jobs.append(('trawler',g,n,parent))
 with ProcessPoolExecutor(max_workers=5) as p:out=list(p.map(build,jobs))
 lookup={h['id']:h for h in out};cat.write_text(json.dumps([lookup.get(h['id'],h) for h in hs],indent=2)+'\n')
if __name__=='__main__':main()
