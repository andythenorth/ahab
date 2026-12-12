"""Face-local indexed finish for open collier holds; no geometry or alpha edits."""
import numpy as np


def paint_coaming(pixels, inner, outer, shade, x, z, part, floor, projected_x, *, soft=False):
    a,b,l,u,z0,zt=part['box']
    # Only the depth above the real visible floor participates in the gradient.
    t=np.clip((z-floor)/max(zt-floor,1e-6),0,1)
    ramp=np.asarray([3,5,7,9] if soft else [2,4,7,10])
    pixels[inner]=ramp[np.minimum((t[inner]*4).astype(int),3)]
    pixels[outer]=np.asarray([145,146,147,148])[shade[outer]]
    if part['hold_style'] not in ('port','starboard') or projected_x<.05:
        return
    start,end=part['hold_span'];length=end-start
    # Centre evenly spaced ribs in a physical bay. A stripe must cover at least
    # one ray sample across the projected longitudinal axis, even obliquely.
    sample=1/projected_x
    count=max(1,round(length/max(3.1 if soft else 2.7,2.3*sample)))
    pitch=length/count
    phase=np.abs(np.mod(x-start,pitch)-pitch/2)
    rib=outer&(phase<=min(.48*pitch,max(.43,.515*sample)))
    pixels[rib]=np.asarray([144,144,145,146])[shade[rib]]
    # Sparse inner stiffeners remain in the same physical plane; the depth ramp
    # is preserved by darkening rather than replacing it with one flat colour.
    inside=inner&(np.abs(np.mod(x-start,length/max(2,round(length/4.2)))-length/max(2,round(length/4.2))/2)<=.38)
    pixels[inside]=np.maximum(2,pixels[inside].astype(int)-2)


def paint_floor(pixels, mask, x, y, part, view, *, soft=False):
    """Depth cue across the visible aperture: light far edge, dark near edge.

    Evaluate in local hull coordinates, independent of sprite crop/position.
    Cross-beam gradient dominates broadside; the longitudinal gradient takes
    over at end-on headings. The physical floor stays flat and unchanged.
    """
    a,b,l,u,_,_=part['box'];vx,vy=abs(view[0]),abs(view[1]);w=vx+vy
    tx=np.clip((x[mask]-a)/max(b-a,1e-6),0,1)
    ty=np.clip((y[mask]-l)/max(u-l,1e-6),0,1)
    if view[0]<0:tx=1-tx
    if view[1]<0:ty=1-ty
    depth=(tx*vx+ty*vy)/max(w,1e-6)
    ramp=np.array([7,6,5,4,3] if soft else [8,7,5,3,2])
    values=ramp[np.minimum((depth*len(ramp)).astype(int),len(ramp)-1)]
    start,end=part['hold_span'];pitch=(end-start)/max(2,round((end-start)/5.2))
    phase=abs(np.mod(x[mask]-start,pitch)-pitch/2)
    # Restrained stiffener shadows continue the longitudinal rhythm down the
    # aperture, without adding physical ribs or touching the coaming edge.
    rib=phase<.56
    values[rib]=np.maximum(2,values[rib]-(1 if soft else 2))
    pixels[mask]=values


def paint_interior(pixels, mask, x, y, z, bounds, top, up_local, projected_x, *, stiffeners=True):
    """One continuous projected-depth ramp across walls and floor.

    The far upper aperture is lightest; progressively deeper ray hits are
    darker. Both faces use the same physical aperture, depth and rib stations.
    No image-space banding, pixel copying or additional mesh surfaces.
    """
    a,b,l,u,_,floor=bounds
    ux,uy,uz=up_local
    span=(b-a)*abs(ux)+(u-l)*abs(uy)+(top-floor)*abs(uz)
    dx=np.clip(x[mask],a,b);dy=np.clip(y[mask],l,u)
    depth=((b-dx if ux>=0 else dx-a)*abs(ux)+
           (u-dy if uy>=0 else dy-l)*abs(uy)+
           np.clip(top-z[mask],0,top-floor)*abs(uz))/max(span,1e-6)
    ramp=np.array([9,8,7,6,5,4,3,2])
    values=ramp[np.minimum((np.clip(depth,0,1)*len(ramp)).astype(int),len(ramp)-1)]
    if stiffeners and projected_x>.05:
        pitch=(b-a)/max(1,round((b-a)/4.8))
        rib=abs(np.mod(dx-a,pitch)-pitch/2)<min(.24*pitch,.51/projected_x)
        values[rib]=np.maximum(1,values[rib]-2)
    pixels[mask]=values
