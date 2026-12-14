"""Explicit resolved support relations, separate from contact inference.

The v1 primary ``on`` remains the attachment/legacy transformation parent.
Optional ``also_on`` lists additional authored structural supports. All edges
must lead to the hull. They do not by themselves certify physical contact.
"""


def support_parents(node):
    primary = node['on']
    extra = node.get('also_on', [])
    if not isinstance(extra, (list, tuple)):
        raise ValueError(f"{node['id']}: also_on must be a sequence of support IDs")
    parents = (primary, *extra)
    if any(not isinstance(p, str) or not p for p in parents) or len(set(parents)) != len(parents):
        raise ValueError(f"{node['id']}: invalid or repeated support ID")
    return parents


def support_index(nodes):
    """Validate the complete dependency DAG, without reordering mesh parts."""
    by = {}
    for node in nodes:
        name = node['id']
        if not isinstance(name, str) or not name or name == 'hull' or name in by:
            raise ValueError(f'Invalid or duplicate part ID: {name}')
        by[name] = support_parents(node)
    visiting, done = set(), {'hull'}

    def visit(name):
        if name in done:
            return
        if name in visiting or name not in by:
            raise ValueError(f'Missing or cyclic support for {name}')
        visiting.add(name)
        for parent in by[name]:
            visit(parent)
        visiting.remove(name)
        done.add(name)

    for name in by:
        visit(name)
    return by


def attached_forest(nodes, roots):
    """Primary attachment descendants, in original mesh order.

    Secondary edges do not create motion ownership. Reject partial movement of
    a multiply supported component before making any mutation. No assumption
    that the input is already topologically sorted.
    """
    by = support_index(nodes)
    roots = tuple(roots)
    if not roots or len(set(roots)) != len(roots) or any(root not in by for root in roots):
        raise ValueError(f'Unknown, empty or repeated attachment roots: {roots}')
    selected = set(roots)
    while True:
        extended = selected | {name for name, parents in by.items() if parents[0] in selected}
        if extended == selected:
            break
        selected = extended
    for name, parents in by.items():
        if len(parents) > 1 and ((name in selected and not set(parents) <= selected)
                                 or (name not in selected and set(parents) & selected)):
            raise ValueError(f'{name}: partial transformation of multiple supports')
    return [node for node in nodes if node['id'] in selected]


def attached_subtree(nodes, root):
    return attached_forest(nodes, (root,))
