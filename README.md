# Ahab Variant Studio

## Build and run

From the `ahab-ui/` directory, with Python 3 installed:

```sh
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python -m ui
```

Open the [Studio](http://127.0.0.1:8765/).

## Test

In the development checkout, run `make test` after installing the requirements.

Generate a 128 px coastal freighter and choose **Render pixel hints**. Check that Inspect shows eight headings. Select **Keep** and **Include hints in export**, then export the candidate. Check the ZIP for the base and hinted sheets and editable indexed overlays.

## Further information

- Hull, equipment and primitive browsers are linked from the [Studio](http://127.0.0.1:8765/).
- Recipe generation and supported hulls are defined in [composer.py](src/composer.py) and the [hull catalogue](vocabulary/hulls/catalog.json).
- Preview and export routes are defined in [ui/__main__.py](ui/__main__.py).
