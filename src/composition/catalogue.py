"""Catalogue metadata is derived from the executable definitions, not an inventory copy."""
import json
from . import materials, decals, components, specimens, mesh_geometry
from ..palette import load_palette
from ..paths import APP_ROOT

# References to representative family renders, not pixel-level evidence for all
# profiles/styles. No claim that every entry is visible in the selected recipe.
APPLICATIONS = {
    'Conventional freight': 'gcv', 'GCV': 'gcv', 'Collier': 'bulker', 'Reviewed collier': 'collier-r23',
    'RoPax': None, 'Barge': 'barge', 'Inland barges': 'barge',
    'Gen 2 passenger': 'pax', 'Gen 2 mail packet': 'mail',
    'Cargo liner': 'packet', 'Reefer': 'reefer', 'Freight': 'packet',
}


def catalogue(kind):
    modules = {'materials': materials, 'decals': decals, 'components': components, 'specimens': specimens, 'meshes': mesh_geometry}
    module = modules[kind]
    palette = load_palette()
    path = APP_ROOT/'composition-previews'/'manifest.json'
    manifest = json.loads(path.read_text()) if path.exists() else {'previews': {}, 'applications': {}}
    rows=[]
    for entry in module.definitions():
        row=entry.metadata()
        row['swatches']=[{'index': index, 'rgb': palette[3*index:3*index+3]} for index in row['palette']]
        row['previews']=manifest['previews'].get(entry.id,[])
        families=dict.fromkeys(APPLICATIONS.get(a) for a in row['applications'])
        if kind=='components' and entry.operation=='mast':families={'collier-r23':None}
        row['examples']=[manifest['applications'][f] for f in families if f in manifest['applications']]
        row['links']=[]
        def link(target, identifier):
            definition=modules[target].get(identifier)
            return {'kind':target,'id':identifier,'name':definition.name}
        if kind=='components':
            row['links'] += [link('materials',ref) for ref in entry.material_ids]
            row['links'] += [link('decals',ref) for ref in entry.decal_ids]
            row['links'] += [link('meshes',ref) for ref in getattr(entry,'mesh_ids',())]
        elif kind=='meshes':
            row['links'] += [link('components',c.id) for c in components.definitions() if entry.id in getattr(c,'mesh_ids',())]
        elif kind in ('materials','decals'):
            row['links'] += [link('components',c.id) for c in components.definitions()
                             if entry.id in (c.material_ids if kind=='materials' else c.decal_ids)]
            row['links'] += [link('specimens',ref) for ref in dict.fromkeys(p['specimen'] for p in row['previews'] if p.get('specimen'))]
            row['finished_components']=[{'id':c.id,'label':c.name,'images':manifest['previews'].get(c.id,[])[:2]}
                for c in components.definitions() if entry.id in (c.material_ids if kind=='materials' else c.decal_ids)]
        elif kind=='specimens':
            row['links'] += [link(target,d.id) for target in ('materials','decals') for d in modules[target].definitions()
                             if any(p.get('specimen')==entry.id for p in manifest['previews'].get(d.id,[]))]
        rows.append(row)
    return {'kind':kind, 'tags':sorted({tag for row in rows for tag in row['tags']}), 'definitions':rows}
