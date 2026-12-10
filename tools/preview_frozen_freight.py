"""Native geometry preview of the frozen R99 library (ordinary Ahab shader)."""
import argparse
from pathlib import Path
from src.frozen_freight import load,verify
from src.render_variants import task,DIRS

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('size',type=int,choices=(80,96,112,128));p.add_argument('variant',choices=('A','B','C'));p.add_argument('out',type=Path);p.add_argument('--headings',nargs='+',choices=DIRS,default=['SW','E']);a=p.parse_args()
    verify();s,idx,r=load(a.size,a.variant,'liner');_,_,q=load(a.size,a.variant,'reefer');a.out.mkdir(parents=True,exist_ok=True);task((s,idx,[r,q],a.headings,a.out))
if __name__=='__main__':main()
