from pathlib import Path
import cairosvg, html
O=Path(__file__).parent
# Reuse only drawing primitives from original study, not its ship grammar.
exec((O/'draw.py').read_text().split('def ship(')[0])
HULL='#38464c'; HOUSE='#d9d0b6'; DECK='#a18c70'; HATCH='#635f54'; WIN='#34434b'; GEAR='#5a5950'
# fc end, poop start, bridge position, casing end, well height, forecastle rise, poop rise, bridge height, funnel height, hatch count, gear arrangement, continuous poop, house colour
P=[(.20,.66,.69,.94,5.4,3.4,2.4,2.6,8.2,1,0,True,HOUSE),(.18,.59,.64,.92,5.0,3.6,0.8,2.9,8.5,1,1,False,'#b78d58'),(.25,.68,.70,.93,5.2,4.0,1.0,2.1,10.0,2,0,False,HOUSE),(.21,.60,.65,.93,5.6,3.2,2.8,3.0,7.8,2,2,True,HOUSE),(.16,.70,.72,.95,6.0,2.6,2.0,3.0,8.1,3,2,True,HOUSE)]
def vessel(a,x,y,n,scale,p):
 fc,po,br,end,d,fr,pr,bh,fh,hc,gear,integral,hcol=p
 # modest size-dependent scaling of heights rather than proportionate scaling.
 hscale=0.85+(n-44)*.003; d*=hscale; fr*=hscale; pr*=hscale; bh*=hscale; fh*=hscale
 a.add(f'<g transform="translate({x} {y}) scale({scale})">'); X=lambda t:t*n
 # raised forecastle and poop; radiused well shoulders; short counter, slightly raked stem
 z=-d; fore=z-fr; aft=z-pr
 pth=f'M 0 {fore-.6} Q {X(.045)} {fore-.12} {X(.085)} {fore} H {X(fc)-1.1} Q {X(fc)} {fore} {X(fc)} {fore+1.1} L {X(fc)+.1} {z-.8} Q {X(fc)+.25} {z} {X(fc)+1.3} {z} H {X(po)-1.2} Q {X(po)} {z} {X(po)} {z-.9} L {X(po)} {aft+.65} Q {X(po)} {aft} {X(po)+.85} {aft} H {X(.89)} Q {X(.96)} {aft-.1} {n} {aft-.8} Q {n-.05} {z+2.1} {X(.966)} -.2 Q {X(.93)} 1.65 {X(.88)} 1.8 H {X(.085)} Q {X(.035)} 1.3 {X(.025)} -.4 Z'
 a.path(pth,HULL,INK,.29)
 a.path(f'M {X(.026)} 0 H {X(.963)} Q {X(.93)} 1.65 {X(.88)} 1.8 H {X(.085)} Q {X(.035)} 1.3 {X(.026)} 0Z',LOWER)
 a.line(X(.035),-.25,X(.96),-.25,'#a2a29a',.17)
 # cargo hatches sit within well, not large raised boxes above bulwarks
 lo=fc+.035; hi=po-.028; gap=.022; step=(hi-lo+gap)/hc
 for i in range(hc):
  xx=lo+i*step; ww=step-gap; a.rect(X(xx),z-.95,X(ww),.95,DECK,INK,.18); a.rect(X(xx)-.2,z-1.13,X(ww)+.4,.25,HATCH,INK,.12)
 # machinery casing extends towards stern, flush with raised deck or on low deck
 base=aft; top=base-(1.5 if integral else 2.3)*hscale
 a.path(f'M {X(br-.035)} {base} L {X(br-.012)} {top} H {X(end)} V {base} Z',hcol,INK,.22)
 # narrow forward bridge and long low casing
 bw= min(.115*n,10.1); bx=X(br)-.55
 bt=top-bh
 a.rect(bx,bt,bw,bh,hcol,INK,.22); a.rect(bx-.4,bt-.33,bw+.8,.33,hcol,INK,.17)
 for j in range(int(bw/1.6)):
  a.rect(bx+.45+j*1.6,bt+.45,.91,.8,WIN)
 for j in range(int((X(end)-bx)/3.2)):
  a.rect(bx+1.3+j*3.2,top+.6,.52,.48,WIN)
 # funnel rises from low casing, not bridge top
 fx=bx+bw+1.1; fw=2.0*hscale; ft=top-fh
 a.path(f'M {fx-fw/2} {top} L {fx-fw/2+.45} {ft} H {fx+fw/2+.45} L {fx+fw/2} {top} Z','#a28b68',INK,.23)
 a.path(f'M {fx-fw/2+.45} {ft} H {fx+fw/2+.45} L {fx+fw/2+.37} {ft+1.5} H {fx-fw/2+.37} Z',INK)
 # aft boat, low vents and forecastle fittings
 b1=X(end)-5.4; a.path(f'M {b1} {top-.85} h 5.6 q -.8 1.1 -1.6 1.1 h -2.8 Z','#e5e0d0',INK,.18)
 a.rect(X(.11),fore-.65,1.1,.65,GEAR)
 # no stays: actual derrick booms only; mast bases adjacent to well, tall enough to stand above funnel
 def mast(t,targets,ht,base):
  mx=X(t); a.line(mx,base,mx+.25,base-ht,GEAR,.40); a.line(mx-.65,base-ht*.73,mx+.9,base-ht*.73,GEAR,.25)
  for tg in targets: a.line(mx,base-.9,X(tg),base-ht*.47,GEAR,.50)
 mast(fc-.035,[min(po-.1,fc+.22)],(14.0 if gear==1 else 13.2)*hscale,fore)
 if gear==2: mast(po-.02,[po-.20],12.1*hscale,z)
 elif gear==0: mast(.94,[],8.8*hscale,aft)
 a.add('</g>')
a=Art(1120,850); a.text(28,36,'05 / All-aft steam coaster — revised grammar',25,bold=True); a.text(28,63,'Drawn from the five supplied references • nominal 96px LOA • no stays or rigging',14,MUT)
labels=[('A','Raised poop / single well'),('B','Low poop / long timber-coloured casing'),('C','Deep forecastle / slender funnel'),('D','Pronounced well / two working derricks'),('E','Longer cargo run / three hatches')]
for i,(letter,lab) in enumerate(labels):
 xx=28+(i%2)*550; yy=105+(i//2)*240
 a.text(xx,yy,letter,18,MUT,True); a.text(xx+33,yy,lab,17,INK,True)
 vessel(a,xx+12,yy+178,96,5.15,P[i]); a.line(xx+12,yy+178,xx+506,yy+178,'#a9b9bb',.7); a.line(xx,yy+205,xx+522,yy+205,'#d2d3ca')
a.save('05_gcv_reference_study')
a=Art(1120,620); a.text(28,36,'06 / Length-dependent GCV arrangements',25,bold=True); a.text(28,63,'Constant drawing scale • heights grow slowly with LOA • side elevations, not game sprites',14,MUT)
for i,(n,pi) in enumerate([(44,1),(64,0),(80,2),(96,3),(112,4),(128,4)]):
 xx=30+(i%2)*550; yy=100+(i//2)*165
 a.text(xx,yy+12,f'{n}px  /  {labels[pi][0]}',17,INK,True)
 vessel(a,xx+12,yy+125,n,3.8,P[pi]); a.line(xx+12,yy+125,xx+12+n*3.8,yy+125,'#a9b9bb',.7); a.line(xx,yy+145,xx+522,yy+145,'#d2d3ca')
a.save('06_gcv_length_study')
