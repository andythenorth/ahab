"""Gen 2 geared mail packets: reviewed, native-size architectural templates.

Select a complete compatible arrangement before selecting independent coatings.
Cargo equipment is attached to the resolved arrangement, not scattered over free
space. Both passenger-mail and packet-mail retain their own hull families.
"""
import copy,json
from ..paths import APP_ROOT
from .operations import rng
from .steam_mail import set_style,PRODUCTION_STYLES
from .resolved import graph_from_parts, build_resolved_parts
from .equipment_attachments import resolve, mast_attachment

PRIMARY={44:'M11',64:'M13',80:'M12',96:'M14',112:'M15',128:'M19'}

def arrangements(h):
    return json.loads((APP_ROOT/'vocabulary/hulls'/h['id']/'arrangements.json').read_text())

def compose(h,seed,index,strength,selection):
    from ..composer import hull_input
    hull_input(h)  # verify frozen hull and arrangement checksums
    n=h['length_px'];pool=arrangements(h)
    if strength:
        # A complete cycle without duplicates, even in the mixed lineage pool.
        i=index-index//4 if selection in ('auto','continuous') else index
        item=pool[(rng(seed,'mail-packet',n,'form').randrange(len(pool))+i)%len(pool)]
    else:
        item=next(e for e in pool if e['form']==PRIMARY[n])
    r=copy.deepcopy(item['recipe']);form=item['form'];slot=index if strength else 0
    r.pop('mail_mesh_study',None);r.pop('steam_study',None)
    r.update(id=f'g2-mail-{n}-{index:04d}',hull_id=h['id'],seed=seed,ordinal=index,
             strength=strength,hull_selection=selection,variant='generated',grammar_version=4,
             mail_packet=True,mail_lineage='geared-packet',mail_form=form,
             mail_packet_equipment=copy.deepcopy(item['equipment']),
             primitive_ids={'form':form,'foundation':h['id']},label=f'Packet {form} / '+r['architecture'])
    style=rng(f'{seed}:{slot}','mail-packet',n,'glazing').choice(PRODUCTION_STYLES) if strength else 'C1'
    white=rng(f'{seed}:{slot}','mail-packet',n,'bulwark-paint').choice((False,True))
    r['mail_bulwark_colour']='white' if white else 'hull'
    if n>=80:
        if white:r['mail_bulwark_paint']='white'
    else:
        for p in r['preview_parts']:
            if p.get('rail_colour'):p['rail_colour']=r['mail_bulwark_colour']
    set_style(r,style)
    assert build_resolved_parts(r['house_graph'])==r['preview_parts']
    r['geometry_source']='house_graph'
    # The frozen mail arrangement authors the bridge signal mast first after
    # the cargo mast pairs; any following stern lines retain hull coordinates.
    bridge=next(p for p in r['preview_parts'] if p['name']=='wheelhouse')
    signal=2*len(r['mail_holds'])
    line=r['mail_packet_equipment']['mast_lines'][signal]
    if abs(line[0][2]-bridge['box'][5]+.08)>1e-6:
        raise ValueError('Signal mast no longer matches the reviewed roof anchor')
    r['house_graph']['equipment_attachments']=[mast_attachment(bridge['name'],bridge,{'mast_lines':[signal]})]
    from .steam_roles import mail
    mail(r['house_graph'])
    from .mail_cargo import author
    r['house_graph']['mail_cargo']=author(r)
    return r

def equipment(r,parts=None,*,spec=None):
    """Resolve anchored cargo groups. Cargo masts belong to the cargo gear,
    while the bridge signal mast and optional stern mast are independent.
    Preserve the reviewed drawing order when all layers are enabled.
    """
    eq=resolve(r,r['mail_packet_equipment'],parts);opt=r['overlays']
    graph=r.get('house_graph',{})
    rows=graph.get('mail_cargo') if r.get('geometry_source')=='house_graph' else None
    if rows is not None:
        from .mail_cargo import resolve as resolve_cargo
        from .resolved import recipe_graph_parts
        if spec is None:
            from ..composer import HULLS,hull_input
            spec,_=hull_input(next(h for h in HULLS if h['id']==r['hull_id']))
        eq=resolve_cargo(spec,rows,parts if parts is not None else recipe_graph_parts(r),eq)
    count=2*len(rows if rows is not None else r['mail_holds']);cargo=eq['mast_lines'][:count];signal=eq['mast_lines'][count:]
    if not opt.get('hatches'):eq['hatches']=[]
    if not opt.get('gear'):eq['gear_lines']=[];eq['gear_solids']=[];cargo=[]
    if not opt.get('masts'):signal=[]
    eq['mast_lines']=cargo+signal
    return eq
