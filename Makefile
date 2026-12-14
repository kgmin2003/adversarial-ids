# Use the project's virtual environment if it exists, so `make` works
# without activating it first; otherwise fall back to python3.
PYTHON ?= $(shell [ -x .venv/bin/python ] && echo .venv/bin/python || echo python3)

.PHONY: ingest profile train attack defend dashboard test

ingest:
	$(PYTHON) -m aml_ids.ingest

profile:
	$(PYTHON) -m aml_ids.db --profile

train:
	$(PYTHON) -m aml_ids.train

attack:
	$(PYTHON) -m aml_ids.attack

defend:
	$(PYTHON) -m aml_ids.defend

dashboard:
	$(PYTHON) -m streamlit run app/dashboard.py

test:
	$(PYTHON) -m pytest -q
