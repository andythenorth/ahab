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

In a development checkout, after installing requirements:

```sh
make test
```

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
