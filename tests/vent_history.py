"""Historical fixture replay only: pre-0.6.68 bell-vent box translation."""
from contextlib import contextmanager
from unittest.mock import patch
from src.freight_layout import arrangements

@contextmanager
def historical_vent_geometry():
    current = arrangements.translate_vertical
    def legacy(part, delta):
        if part['name'].startswith('bell-vent-'):
            part['box'][4] += delta
            part['box'][5] += delta
        else:
            current(part, delta)
    with patch.object(arrangements, 'translate_vertical', legacy):
        yield
