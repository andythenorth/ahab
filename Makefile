PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
JOBS ?= 8
TEST_OUT ?= runs/regression
TEST_ARGS ?=
# JOBS=0 runs serially without pytest-xdist. Default is local parallel testing.
REPORT = $@
WORKERS = $(if $(filter 0,$(JOBS)),,-n $(JOBS))

.PHONY: test test-design test-machinery test-checks test-all test-parallel
# Routine vessel/grammar work also verifies the validators.
test: FILTER = -m "design or checks"
test-design: FILTER = -m design
test-machinery: FILTER = -m machinery
test-checks: FILTER = -m checks
test-parallel: REPORT = regression
test test-design test-machinery test-checks test-all test-parallel: check-libraries
	mkdir -p "$(TEST_OUT)"
	AHAB_RASTER_CAPTURE= bash -o pipefail -c '"$(PYTHON)" -m pytest $(WORKERS) tests --strict-markers $(FILTER) --tb=short --durations=20 --junitxml="$(TEST_OUT)/$(REPORT).xml" $(TEST_ARGS) 2>&1 | tee "$(TEST_OUT)/$(REPORT).log"'

.PHONY: zip
zip:
	git archive --format=zip --prefix=ahab/ --output=../ahab.zip HEAD

.PHONY: check-libraries
check-libraries:
	"$(PYTHON)" -m src.composition.check

.PHONY: composition-previews
composition-previews:
	"$(PYTHON)" -m tools.build_composition_catalogue
