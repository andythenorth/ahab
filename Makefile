PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)

.PHONY: test
test:
	"$(PYTHON)" -m unittest discover -s tests

.PHONY: zip
zip:
	git archive --format=zip --prefix=ahab/ --output=../ahab.zip HEAD
