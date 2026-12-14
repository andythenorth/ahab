"""Longitudinal clearance of a physical cylinder from its supporting roof."""
from math import isfinite


def plan_aft_clearance(funnel_span, diameter, support_end, bridge_end, *,
                       target, bridge_span_gap=.4):
    """Return forward funnel and necessary helm displacements, in native units.

    The caller owns the architecture and accommodates the helm movement.
    """
    a,b = funnel_span
    if not all(isfinite(v) for v in (a,b,diameter,support_end,bridge_end,target,bridge_span_gap)) or not (
        0 < diameter <= b-a+1e-7 and target >= 0 and bridge_span_gap >= 0
    ):
        raise ValueError('Invalid longitudinal funnel clearance inputs')
    old = support_end-(a+b+diameter)/2
    delta = max(0.,target-old)
    available = max(0.,a-bridge_end-bridge_span_gap)
    return delta, max(0.,delta-available)


def supported_lower_front(current, upper_front, original):
    """Recover cargo space without extending beyond the upper storey support
    or the original lower-house front. Native longitudinal coordinates.
    """
    if not all(isfinite(v) for v in (current, upper_front, original)) or current > upper_front + 1e-7:
        raise ValueError('Invalid lower-house support front')
    return current + max(0., min(upper_front, original) - current)
