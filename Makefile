export PYTHONPATH := src:.
PYTHON := .venv/bin/python
.PHONY: bootstrap lint test discover plan validate report build scan verify release-plan

bootstrap:
	uv sync --locked

lint:
	.venv/bin/ruff check .
	actionlint
	zizmor --offline --persona auditor .github/workflows

test:
	$(PYTHON) -m pytest -q

discover plan validate:
	$(PYTHON) -m images $@

report:
	$(PYTHON) -m tools.catalog_report

build scan verify release-plan:
	$(PYTHON) -m images $(if $(filter release-plan,$@),promote,$@) "$(ID)" --arch "$(ARCH)" $(if $(DIGEST),--digest "$(DIGEST)") $(if $(DIRECTORY),--directory "$(DIRECTORY)") $(if $(HASH),--manifest-sha256 "$(HASH)")
