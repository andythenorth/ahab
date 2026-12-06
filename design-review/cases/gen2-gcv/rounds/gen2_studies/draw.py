from pathlib import Path
import cairosvg, html
O=Path(__file__).parent
BG='#f7f5ef'; INK='#25333a'; HULL='#3b4d56'; LOWER='#894d43'; HOUSE='#ddd9c8'; WIN='#344a55'; DECK='#9c8b73'; HATCH='#575f5c'; MUT='#617078'; GEAR='#5b6565'
class Art:
 def __init__(self,w,h): self.w=w; self.h=h; self.a=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">']; self.rect(0,0,w,h,BG)
 def add(self,s):self.a.append(s)
 def rect(self,x,y,w,h,f,st='none',sw=1):self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{f}" stroke="{st}" stroke-width="{sw}"/>')
 def path(self,d,f='none',st='none',sw=1):self.add(f'<path d="{d}" fill="{f}" stroke="{st}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"/>')
 def line(self,x,y,x2,y2,st=INK,sw=1):self.path(f'M{x} {y} L{x2} {y2}','none',st,sw)
 def text(self,x,y,s,size=15,color=INK,bold=False):self.add(f'<text x="{x}" y="{y}" fill="{color}" font-family="DejaVu Sans, sans-serif" font-size="{size}" font-weight="{700 if bold else 400}">{html.escape(s)}</text>')
 def save(self,name):
  v=''.join(self.a)+'</svg>'; (O/(name+'.svg')).write_text(v); cairosvg.svg2png(bytestring=v.encode(),write_to=str(O/(name+'.png')),scale=1.5)

def ship(a,x,y,L,kind,size=96):
 # local units: nominal sprite length, with schematic fixed deck heights for size comparison.
 s=L/size; a.add(f'<g transform="translate({x} {y}) scale({s})">')
 n=size; X=lambda q: round(q*n,3)
 # freeboard at midships, raised quarterdeck, forecastle and rounded counter
 liner=kind.startswith('L'); bulk=kind.startswith('B'); high=kind=='L3'; quarter=kind in ('G2','G4','G5','L1','L2','B2','B3');
 d= (7.8 if liner else 5.7 if bulk else 6.5) + (n-96)*.023
 if high:d+=1.5
 fq=2.0 if high else 3.0; qh=2.0 if quarter else 0; qpos={'G2':.49,'G4':.41,'G5':.42,'L1':.61,'L2':.49,'B2':.40,'B3':.29}.get(kind,.70)
 fcx=.14 if kind!='L3' else .17
 z=lambda t: -d-(qh if t>=qpos else 0)
 # upper deck/hull outline: bow rakes in towards water; no excessive sheer
 p=f'M 0 {-d-fq-1.1} Q {X(.07)} {-d-fq-.2} {X(fcx)} {-d-fq} L {X(fcx)} {-d} L {X(qpos)} {-d} L {X(qpos)} {-d-qh} L {X(.88)} {-d-qh} Q {X(.96)} {-d-qh-.1} {n} {-d-qh-1} Q {n+.15} {-d*.5} {X(.973)} -.7 Q {X(.95)} 1.5 {X(.90)} 2.0 L {X(.105)} 2 Q {X(.05)} 1.1 {X(.035)} -.8 Z'
 a.path(p,HULL,INK,.32)
 a.path(f'M {X(.035)} 0 L {X(.976)} 0 Q {X(.95)} 1.5 {X(.90)} 2 L {X(.105)} 2 Q {X(.05)} 1.1 {X(.035)} 0 Z',LOWER)
 a.line(X(.05),-1.0,X(.965),-1.0,'#9aa4a0',.20)
 a.path(f'M 0 {-d-fq-1.1} Q {X(.07)} {-d-fq-.2} {X(fcx)} {-d-fq} L {X(fcx)} {-d} L {X(qpos)} {-d} L {X(qpos)} {-d-qh} L {X(.88)} {-d-qh} Q {X(.96)} {-d-qh-.1} {n} {-d-qh-1}', 'none', '#ac9b82',.35)
 # all longitudinal intervals expressed as fractions LOA; gear supports are deck anchored.
 def block(lo,hi,h,base=None,fill=HOUSE):
  b=z((lo+hi)/2) if base is None else base; a.rect(X(lo),b-h,X(hi-lo),h,fill,INK,.25); a.line(X(lo),b-h,X(hi),b-h,'#f4ecda',.28); return b-h
 def bridge(lo,hi,h=3.3,base=None):
  top=block(lo,hi,h,base); a.rect(X(lo)-.45,top-.45,X(hi-lo)+.9,.45,HOUSE,INK,.16)
  for k in range(max(2,int(X(hi-lo)/1.55))):
   xx=X(lo)+.55+k*1.45
   if xx+.8<X(hi): a.rect(xx,top+.55,.83,.95,WIN)
  return top
 def ports(lo,hi,base):
  for k in range(int(X(hi-lo)/2.45)):
   xx=X(lo)+1.2+k*2.45; a.rect(xx,base+1.25,.55,.55,WIN)
 def funnel(t,b,ht=7.8,w=2.7):
  xx=X(t); a.path(f'M {xx-w/2} {b} L {xx-w/2+.7} {b-ht} L {xx+w/2+.7} {b-ht} L {xx+w/2} {b} Z','#78684f',INK,.27); a.path(f'M {xx-w/2+.7} {b-ht} L {xx+w/2+.7} {b-ht} L {xx+w/2+.55} {b-ht+1.6} L {xx-w/2+.55} {b-ht+1.6} Z',INK)
 def hatch(lo,hi):
  b=z((lo+hi)/2); a.rect(X(lo),b-1.65,X(hi-lo),1.65,DECK,INK,.22); a.rect(X(lo)-.3,b-1.85,X(hi-lo)+.6,.5,HATCH,INK,.18)
 def mast(t,targets,ht=13):
  b=z(t); xx=X(t); a.line(xx,b,xx+.55,b-ht,GEAR,.55); a.line(xx-.8,b-ht+2,xx+1.6,b-ht+2,GEAR,.37)
  for target in targets:
   a.line(xx,b-1.5,X(target),b-ht*.62,GEAR,.48)
 def vent(t,b):
  xx=X(t); a.path(f'M{xx} {b} V{b-2.3} Q{xx} {b-3.2} {xx+1.0} {b-3.2} H{xx+1.4}', 'none',GEAR,.6)
 def house(lo,hi,blo,bhi,ft,extra=0):
  b=block(lo,hi,3.0+extra); ports(lo,hi,b); bridge(blo,bhi,3.1,b); funnel(ft,b,8.0 if liner else 7.4,3.0 if liner else 2.6); vent(min(hi-.025,ft+.055),b)
 def split(lo,hi,al,ar,ft):
  b=block(lo,hi,2.65); ports(lo,hi,b); bridge(lo+.012,hi-.012,3,b); b2=block(al,ar,2.9); funnel(ft,b2,7.8,2.8); vent(min(ar-.02,ft+.045),b2)
 if kind=='G1':
  hs=[(.18,.40),(.43,.71)] if n>=80 else [(.19,.69)]; house(.73,.94,.745,.825,.875); [hatch(*h) for h in hs]; mast(.155,[.32],12); mast(.72,[.55],13)
 elif kind=='G5':
  house(.76,.95,.77,.85,.895,.6); [hatch(*h) for h in [(.17,.36),(.45,.59),(.62,.73)]]; mast(.15,[.29],13); mast(.605,[.51,.68],14)
 elif kind=='G2':
  split(.43,.52,.83,.95,.88); [hatch(*h) for h in [(.18,.40),(.56,.79)]]; mast(.155,[.30]); mast(.80,[.66])
 elif kind=='G3':
  house(.39,.61,.40,.49,.55); [hatch(*h) for h in [(.18,.36),(.65,.86)]]; mast(.15,[.29]); mast(.89,[.75]); block(.91,.96,1.7)
 elif kind=='G4':
  split(.32,.41,.82,.95,.89); [hatch(*h) for h in [(.17,.28),(.45,.78)]]; mast(.15,[.25]); mast(.79,[.61])
 elif kind=='L1':
  # two forward hatches, one aft; high continuous quarterdeck behind bridge.
  house(.40,.64,.415,.52,.57,1.0); [hatch(*h) for h in ([(.16,.25),(.28,.37),(.68,.88)] if n>=80 else [(.18,.35),(.68,.87)])]; mast(.265,[.19,.35] if n>=80 else [.33],15); mast(.66,[.80],15); block(.91,.96,1.65)
 elif kind=='L2':
  house(.27,.49,.28,.37,.43,.6); [hatch(*h) for h in [(.16,.24),(.53,.66),(.70,.85)]]; mast(.15,[.22],14); mast(.68,[.58,.80],15); block(.91,.96,1.7)
 elif kind=='L3':
  house(.38,.64,.39,.51,.57,1.2); [hatch(*h) for h in [(.19,.27),(.29,.36),(.67,.77),(.80,.9)]]; mast(.28,[.20,.34],16); mast(.78,[.69,.88],16); block(.92,.97,1.5)
  for t in [.21,.25,.30,.34,.68,.72,.81,.85]:a.rect(X(t),-d+2,.55,.55,'#a5aea7')
 elif kind=='L4':
  b=block(.29,.46,4.1); ports(.29,.46,b); bridge(.305,.42,3.1,b); b2=block(.80,.95,3.2); funnel(.87,b2,7.7,3); [hatch(*h) for h in [(.16,.26),(.49,.62),(.65,.77)]]; mast(.15,[.24],14); mast(.635,[.53,.73],15)
 elif kind=='B1':
  # Dyna-inspired: one fore hatch, two aft where LOA permits
  split(.30,.385,.84,.95,.89); [hatch(*h) for h in ([(.16,.27),(.41,.61),(.64,.81)] if n>=80 else [(.16,.27),(.42,.81)])]
 elif kind=='B2':
  split(.34,.42,.85,.95,.90); [hatch(*h) for h in [(.16,.31),(.45,.82)]]
 elif kind=='B3':
  split(.23,.31,.86,.95,.90); [hatch(*h) for h in [(.15,.205),(.34,.50),(.53,.68),(.71,.83)]]
 # anchors / short bulwark details, no stays
 a.path(f'M {X(.035)} {-d-fq+.4} q .9 .5 .3 1.3 q -.7 .4 -1 -.4','none','#b5b3a6',.35)
 a.add('</g>')

G=[('G1','All-aft steam coaster','Long cargo run; compact stern house.'),('G2','Bridge midships / plant aft','Raised quarterdeck; two generous openings.'),('G3','Central machinery & house','Traditional two-well steam freighter.'),('G4','Forward bridge / plant aft','Unequal wells; strongest overlap with colliers.')]
C=[('L1','Massed central house','Two fore hatches; one aft. Raised quarterdeck.'),('L2','Forward-biased unified house','One fore hatch; two aft; retains Gen 3 affinity.'),('L3','High-sided shelter-deck liner','Continuous deep hull; four small hatches.'),('L4','Forward bridge / plant aft','Separated masses; three piece-goods hatches.')]
B=[('B1','Dyna-derived split layout','One fore hatch, two aft; no gear.'),('B2','Raised quarterdeck collier','One large aft hatch; shorter fore well.'),('B3','Forward-biased bridge','Three aft hatches; long raised cargo deck.')]
def sheet(name,title,subtitle,items):
 a=Art(1120,670 if len(items)>2 else 390); a.text(28,37,title,26,bold=True); a.text(28,64,subtitle,14,MUT); a.line(28,82,1092,82,'#c8cbc4');
 for i,(k,t,desc) in enumerate(items):
  col=i%2; row=i//2; xx=28+col*550; yy=105+row*275
  a.text(xx,yy+18,k,17,MUT,True); a.text(xx+40,yy+18,t,18,INK,True); a.text(xx,yy+43,desc,13,MUT)
  ship(a,xx+15,yy+215,505,k,96); a.line(xx+15,yy+215,xx+520,yy+215,'#9baeb2',.7)
  a.line(xx,yy+255,xx+520,yy+255,'#d2d3ca')
 a.save(name)
sheet('01_gcv','01 / General cargo vessels','Nominal 96px LOA • same length and comparable steam-era deck heights',G)
sheet('02_cargo_liner','02 / Cargo liners','Nominal 96px LOA • greater enclosed volume, finer hatch subdivision',C)
sheet('03_mini_bulker','03 / Mini bulkers','Nominal 96px LOA • Dyna-derived arrangements, with no handling gear',B)
a=Art(1370,760); a.text(28,36,'04 / Preferred family arrangements — length study',26,bold=True); a.text(28,62,'Nominal LOA in sprite pixels • fixed drawing scale • not actual game-view sprites',14,MUT)
for i,n in enumerate([64,96,128]):a.text(218+i*375,100,f'{n}px',18,INK,True)
for j,(label,ks) in enumerate([('GCV', ['G1','G1','G5']),('Cargo liner',['L2','L1','L3']),('Mini bulker',['B2','B1','B3'])]):
 yy=135+j*202; a.text(28,yy+30,label,18,INK,True); a.line(28,yy+180,1340,yy+180,'#d2d3ca')
 for i,(n,k) in enumerate(zip([64,96,128],ks)):
  cx=218+i*375; a.text(cx,yy+25,k,14,MUT); ship(a,cx,yy+152,n*2.55,k,n); a.line(cx,yy+152,cx+n*2.55,yy+152,'#9baeb2',.65)
a.text(28,746,'G5: all-aft raised-quarterdeck variant with three hatches and two cargo masts.',13,MUT)
a.save('04_length_study')
