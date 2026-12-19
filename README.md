# Ahab Variant Studio

## Build and run

From the `ahab-ui/` directory, with Python 3 installed:

```sh
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python -m ui
```

Open <http://127.0.0.1:8765/>.

## Test

In a development checkout, after installing runtime requirements:

```sh
./.venv/bin/python -m pip install pytest pytest-xdist
make test JOBS=8        # routine design + validation controls
make test-design        # geometry, composition, shader/decal application
make test-machinery     # shared machinery, pipeline and historical goldens
make test-checks        # positive and negative validator controls
make test-all           # all three suites; required for substantial refactoring
```

`JOBS=0` runs serially without xdist. Reports and logs are written to
`runs/regression/`. `make test-parallel` remains a full-suite compatibility command.
Direct `pytest tests` and `unittest discover -s tests` also run the complete suite.
See [test policy](design-review/test-policy.md) for required suite selection.

For the targeted cross-platform comparison against hash-verified native samples:

```sh
./.venv/bin/python -m tools.regression_probe runs/regression-probe
```

The probe writes an evidence ZIP, not new expected hashes. See [regression diagnostics](design-review/regression-diagnostics.md) for interpretation.

Optional browser tests require Playwright and Chromium:

```sh
./.venv/bin/python -m pip install playwright
./.venv/bin/python -m playwright install chromium
./.venv/bin/python tools/test_studio_ui.py
```

## Build distribution

```sh
./.venv/bin/python tools/build_dist.py ../ahab-runtime.zip
./.venv/bin/python tools/build_dist.py ../ahab-development.zip --development
```

## Documentation

- [Release history](CHANGELOG.md)
- [Design review](design-review/README.md) (development)
- [Repository conventions](AGENTS.md) (development)
- [Composition vocabulary and specimen laboratory](composition.md)
