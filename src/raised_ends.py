"""Optional R56 tangent raised-end surfaces for the shared Gen 2 Mail G hull.

Native pixel coordinates in the geometry helpers; returned faces in mesh units.
No frozen assets are changed. End wall and deck surfaces are separate meshes,
not a Boolean union. The verified preset is for the 128px hull.
"""
from collections import defaultdict
import math
import numpy as np
from shapely.geometry import LineString, box
from shapely.ops import unary_union, polygonize, triangulate
from . import hull as H, pixel_hints as PH
from .mesh import _face

def lift_for(s,end):
    return s.get("raised_end_lifts_px",{}).get(end,s.get("raised_end_lift_px",1))

def walls(s, original, ends):
    """Coordinates in native units; use the actual upper triangles, no inset.
    A middle top vertex per edge is projected to the original face plane.
    The triangle sharing the complete source edge is exactly coplanar.
    Adjacent upper vertices are shared, with transition triangles above seam.
    """
    rings=np.asarray(H.hull_rings(s))*64; nlo=s["length_px"]; scale=nlo/128; cy=s["beam"]*32
    ids=PH.classify_hull_faces(s,original,H.hull_rings)
    lookup=defaultdict(list)
    def edge(a,b):return tuple(sorted((tuple(a),tuple(b))))
    for f,id in zip(original,ids):
        if id==1:
            for a,b in zip(f.xyz*64,np.roll(f.xyz*64,-1,axis=0)):
                lookup[edge(a,b)].append(f)
    # perimeter sequence, stern port->bow->starboard stern. Exact source vertices.
    p=np.concatenate((rings[::-1,0],rings[:,-1]));n=len(p)
    normals=np.array([lookup[edge(a,b)][0].normals[0] for a,b in zip(p,np.roll(p,-1,axis=0))])
    assert all(len(lookup[edge(a,b)])==1 for a,b in zip(p,np.roll(p,-1,axis=0)))
    bow_extra=(lift_for(s,"bow")-1-s.get("raised_end_wall_reduction_px",{}).get("bow",0))/math.sqrt(.75)
    poop_extra=(lift_for(s,"poop")-1)/math.sqrt(.75)
    rise=2.65
    # upper edge descends aft over a short run, existing sheer retained.
    h=np.interp(p[:,0],np.array([0,9.28,14.72,128])*scale,[rise,rise,0,0]) if "bow" in ends else np.zeros(len(p))
    if "poop" in ends: h+=np.interp(p[:,0],np.array([0,114.24,119.04,128])*scale,[0,0,1.8,1.8])
    if bow_extra and "bow" in ends: h+=np.interp(p[:,0],np.array([0,12.8,14.72,128])*scale,[bow_extra,bow_extra,0,0])
    if poop_extra and "poop" in ends: h+=np.interp(p[:,0],np.array([0,114.24,116.8,128])*scale,[0,0,poop_extra,poop_extra])
    # Optional projected-45 shoulder study. Split only extension edges, using
    # the original hull face normals on each subedge. No base asset edits.
    fillet_stats={}
    def displacement(A,B,h):
        mat=np.stack([A,B])[:,:2];rhs=-np.array([A[2],B[2]])*h
        return np.linalg.solve(mat.T@mat+.025*np.eye(2),mat.T@rhs)
    if s.get('raised_end_fillet_45'):
        # The broadside profile convention is x vs sqrt(.75)*z. The deck
        # break is transverse and stays at the high end of each shoulder.
        # Solve the toe positions against the top of the existing sheer.
        cuts=cuts_for(s)
        xs=rings[:,0,0];zs=rings[:,0,2]
        ranges={}
        for end in ends:
            hi=cuts[end];rise=(2.65+bow_extra if end=='bow' else 1.8+poop_extra)
            sign=1 if end=='bow' else -1
            zhi=float(np.interp(hi,xs,zs))+rise
            lo,upper=0.,7.
            for _ in range(50):
                run=(lo+upper)/2
                if run<math.sqrt(.75)*(zhi-float(np.interp(hi+sign*run,xs,zs))):lo=run
                else:upper=run
            toe=hi+sign*(lo+upper)/2
            ranges[end]=(hi,toe,rise,zhi)
        # insert exact shoulder/toe positions into the perimeter polygon
        points=[];ns=[]
        knots=sorted({v for hi,toe,_,_ in ranges.values() for v in (hi,toe)})
        for i,(a,b) in enumerate(zip(p,np.roll(p,-1,axis=0))):
            points.append(a);ns.append(normals[i]);dx=b[0]-a[0]
            if abs(dx)>1e-9:
                for t in sorted((x-a[0])/dx for x in knots if 1e-8<(x-a[0])/dx<1-1e-8):
                    points.append(a+t*(b-a));ns.append(normals[i])
        p=np.asarray(points);normals=np.asarray(ns);n=len(p);h=np.zeros(n)
        for end,(hi,toe,rise,zhi) in ranges.items():
            x=p[:,0];sign=1 if end=='bow' else -1
            plateau=(x-hi)*sign<=1e-8; ramp=((x-hi)*sign>1e-8)&((x-toe)*sign< -1e-8)
            h[plateau]=rise
            h[ramp]=zhi-np.abs(x[ramp]-hi)/math.sqrt(.75)-p[ramp,2]
            fillet_stats[end]={'high_x':hi,'toe_x':toe,'projected_rise':(zhi-float(np.interp(toe,xs,zs)))*math.sqrt(.75),'nominal_projected_run':abs(hi-toe)}
    # Mail packet: extend the native tangent source edges around the perimeter.
    if s.get("mail_study_rail_height"):
        h=np.maximum(h,float(s["mail_study_rail_height"]))
    q=p.copy();q[:,2]+=h
    for i,(a,b) in enumerate(zip(np.roll(normals,1,axis=0),normals)):
        q[i,:2]+=displacement(a,b,h[i])
    if fillet_stats:
        for end,d in fillet_stats.items():
            # Tangent displacement affects the actual rendered x slightly.
            ii=np.where(np.isclose(p[:,0],d['high_x']))[0];jj=np.where(np.isclose(p[:,0],d['toe_x']))[0]
            d['actual_profile_angles_deg']=[float(math.degrees(math.atan2((q[i,2]-q[j,2])*math.sqrt(.75),abs(q[i,0]-q[j,0])))) for i,j in zip(ii,jj)]
            d['SW_camera_angles_deg']=[float(math.degrees(math.atan2((q[i,2]-q[j,2])*math.sqrt(.75)+(q[i,1]-q[j,1])*.5,abs(q[i,0]-q[j,0])))) for i,j in zip(ii,jj)]
    def inset(v):
        # Roofless wall: narrow interior face, with more restrained thickness near stem.
        target=np.array([(8.8 if v[0]<nlo/2 else 120.0)*scale,cy]);d=target-v[:2]
        v=v.copy();v[:2]+=d*min(.16,.8/max(np.linalg.norm(d),1e-9));return v
    ip=np.array([inset(v) for v in p]);iq=np.array([inset(v) for v in q]);ip[:,2]-=.12
    faces=[];errors=[];seam_edges=[];maxcorr=0.
    def tri(a,b,c,part,out):
        f=_face(a/64,b/64,c/64,'metal',part,outward=out)
        if f is not None:faces.append(f)
        return f
    def quad(a,b,c,d,part,out):tri(a,b,c,part,out);tri(a,c,d,part,out)
    for i in range(n):
        j=(i+1)%n
        if max(h[i],h[j])<1e-9:continue
        a,b=p[i],p[j];u,v=q[i],q[j];normal=normals[i];mid=(u+v)/2;dist=np.dot(mid-a,normal);correct=dist*normal[:2]/np.dot(normal[:2],normal[:2]);mid[:2]-=correct;maxcorr=max(maxcorr,float(np.linalg.norm(correct)))
        f=tri(a,b,mid,'bulwark-outer',normal);assert f is not None
        errors.append(float(np.degrees(np.arccos(np.clip(f.normals[0]@normal,-1,1)))));seam_edges.append([a.tolist(),b.tolist()]);tri(a,mid,u,'bulwark-outer',normal);tri(b,v,mid,'bulwark-outer',normal)
        # Inner face and cap share the exact outer top path, including its mid vertex.
        im=inset(mid);quad(ip[i],iq[i],im,(ip[i]+ip[j])/2,'bulwark-inner',-normal);quad((ip[i]+ip[j])/2,im,iq[j],ip[j],'bulwark-inner',-normal)
        quad(u,mid,im,iq[i],'bulwark-cap',[0,0,1]);quad(mid,v,iq[j],im,'bulwark-cap',[0,0,1]);tri(a,ip[i],(ip[i]+ip[j])/2,'bulwark-inner',[0,0,-1]);tri(a,(ip[i]+ip[j])/2,b,'bulwark-inner',[0,0,-1]);tri(b,(ip[i]+ip[j])/2,ip[j],'bulwark-inner',[0,0,-1])
    # Close the tapered ends; the inner wall extends slightly into the deck.
    active=(h>1e-9)|(np.roll(h,-1)>1e-9)
    for i in range(n):
        if active[i] != active[i-1]:
            tri(p[i],ip[i],iq[i],'bulwark-inner',p[i]-p[i-1] if not active[i] else p[i]-p[(i+1)%n])
    incidence=defaultdict(int)
    for f in faces:
        for a,b in zip(f.xyz,np.roll(f.xyz,-1,axis=0)):
            incidence[edge(np.round(a,12),np.round(b,12))]+=1
    bad=sum(v!=2 for v in incidence.values())
    assert bad==0, (ends,bad)
    return faces,dict(nonmanifold_edges=bad,seam_edges=len(seam_edges),maximum_seam_normal_error_deg=max(errors,default=0),maximum_upper_projection_correction_px=maxcorr,maximum_horizontal_extension_px=float(np.max(np.linalg.norm(q[:,:2]-p[:,:2],axis=1))),rise_max_px=float(h.max()),source_edges=seam_edges,fillets=fillet_stats)

STEP=1/math.sqrt(.75)
CUTS={'bow':11.7,'poop':118.0}
def cuts_for(s):
    return {**({'bow':11.7,'poop':119.3} if s.get('raised_end_fillet_45') else CUTS), **s.get('raised_end_cuts',{})}
def decks(s,fs,ends):
    rings=np.asarray(H.hull_rings(s))*64;xs,zs=rings[:,0,0],rings[:,0,2];new=[];stats={}
    def tri(a,b,c,part,out):
        f=_face(np.asarray(a)/64,np.asarray(b)/64,np.asarray(c)/64,'metal',part,outward=out)
        if f is not None:new.append(f)
    for end in ends:
        cut=cuts_for(s)[end] if s.get("raised_end_native_cuts") else cuts_for(s)[end]*s["length_px"]/128;base=float(np.interp(cut,xs,zs));z=base+STEP*lift_for(s,end);left=end=='bow';region=box(-10,-20,cut,40) if left else box(cut,-20,s["length_px"]+10,40)
        lines=[]
        for f in fs:
            if f.part!='bulwark-inner':continue
            pts=f.xyz*64;v=[]
            for a,b in zip(pts,np.roll(pts,-1,axis=0)):
                if (a[2]-z)*(b[2]-z)<0:v.append((a+(b-a)*(z-a[2])/(b[2]-a[2]))[:2])
            if len(v)!=2:continue
            l=LineString(np.round(v,8)).intersection(region)
            if l.geom_type=='LineString' and l.length>1e-8:lines.append(l)
        ends_at_cut=sorted({round(p[1],8) for l in lines for p in l.coords if abs(p[0]-cut)<1e-7})
        assert len(ends_at_cut)==2,(end,ends_at_cut)
        # round again after clipping; join the inner-wall contour at the transverse break.
        lines=[LineString(np.round(l.coords,8)) for l in lines]
        y0,y1=ends_at_cut;lines.append(LineString([(cut,y0),(cut,y1)]));polys=list(polygonize(unary_union(lines)));assert len(polys)==1,(end,len(polys))
        poly=polys[0];assert poly.is_valid and poly.area>0
        for t in triangulate(poly):
            if not poly.covers(t):continue
            a,b,c=list(t.exterior.coords)[:3];tri([*a,z],[*b,z],[*c,z],'loft-deck',[0,0,1])
        # Step bulkhead extends to original deck and is hidden at both ends by side walls.
        a=[cut,y0,base-.1];b=[cut,y1,base-.1];c=[cut,y1,z];d=[cut,y0,z];out=[1,0,0] if left else [-1,0,0]
        tri(a,b,c,'loft-bulkhead',out);tri(a,c,d,'loft-bulkhead',out)
        stats[end]={'break_x':cut,'original_deck_z':base,'raised_deck_z':z,'step_projected_px':STEP*lift_for(s,end)*math.sqrt(.75),'deck_area':poly.area,'width_at_break':y1-y0,'outline':list(poly.exterior.coords)}
    return new,stats


def normalize_ends(ends):
    """Canonical order for grouping and caching procedural choices."""
    ends=tuple(ends)
    if len(set(ends))!=len(ends) or not set(ends)<= {'bow','poop'}:
        raise ValueError('raised_ends must contain unique bow/poop names')
    return tuple(end for end in ('bow','poop') if end in ends)


def build(spec, base_faces, ends):
    """Return extension faces and deck landing metadata, independent of vessel family."""
    ends=normalize_ends(ends)
    if not ends:
        return [], {'wall':{},'decks':{}}
    if spec.get('generation')!=2 or spec.get('deck_profile')!='continuous' or (not spec.get('raised_end_native_cuts') and (spec['length_px']!=128 or spec.get('name')!='coastal-g2-128-continuous-v2')):
        raise ValueError('R56 raised ends are currently validated only on the 128px Gen 2 continuous Mail G hull')
    if any(lift_for(spec,end) not in (1,1.5,2) for end in ("bow","poop")) or not set(spec.get("raised_end_lifts_px",{})) <= {"bow","poop"}:
        raise ValueError("raised_end_lift_px must be 1, 1.5 or 2")
    fs,stats=walls(spec,base_faces,ends)
    ds,landings=decks(spec,fs,ends)
    return fs+ds, {'wall':stats,'decks':landings}


def with_raised_ends(spec, ends):
    """Copy a frozen hull input for a derived render; bypass its frozen mesh/cache."""
    out=dict(spec)
    out['raised_ends']=list(normalize_ends(ends))
    if out['raised_ends']:
        out.pop('_mesh',None)
        out['new_hull']=True
    return out
