"""Authoring records for live library instances and vessel-owned singleton parts.
Resolve at the authoring boundary, before existing graph fitting/validation.
Do not attach these to mutable resolved parts as a second source of truth.
"""
from copy import deepcopy
from . import mesh_geometry


def resolve(record):
    """Return a new part; never silently substitute a singleton for an instance."""
    name=record['id']
    if not isinstance(name,str) or not name or name=='hull':raise ValueError('Invalid part ID')
    if record['kind']=='instance':
        if set(record)-{'id','kind','mesh','component','origin','parameters'}:raise ValueError('Unexpected instance fields')
        if ('mesh' in record)==('component' in record):raise ValueError('Select one component or legacy mesh reference')
        if 'component' in record:
            from .components import get
            definition=get(record['component'])
        else:definition=mesh_geometry.get(record['mesh'])
        params=dict(record.get('parameters',{}))
        if 'name' in params or 'origin' in params:raise ValueError('Mount and identity are instance fields')
        # Assemblies use their existing specialised instantiation interfaces.
        if definition.operation not in ('funnel','enclosure','fitting'):raise ValueError('Expected single-solid mesh definition')
        return definition.instantiate(record['origin'],name=name,**params)
    if record['kind']=='singleton':
        if set(record)-{'id','kind','derived_from','part'}:raise ValueError('Unexpected singleton fields')
        from .components import get
        try:get(record['derived_from'])
        except KeyError:mesh_geometry.get(record['derived_from'])
        part=deepcopy(record['part'])
        if part.get('name')!=name:raise ValueError('Singleton identity mismatch')
        from ..render_variants import mesh
        mesh([part],1)
        return part
    raise ValueError('Unknown geometry ownership kind')
