# Use the project's virtual environment if it exists, so `make` works
# without activating it first; otherwise fall back to python3.
PYTHON ?= $(shell [ -x .venv/bin/python ] && echo .venv/bin/python || echo python3)

.PHONY: ingest profile train attack defend dashboard test check fix-xgboost-omp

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

# macOS without Homebrew: xgboost needs libomp.dylib. Reuse the copy bundled
# with PyTorch (one OpenMP runtime per process) and re-sign the patched dylib.
# Re-run after reinstalling xgboost. Alternative: `brew install libomp`.
fix-xgboost-omp:
	@L=$$($(PYTHON) -c "import importlib.util,os;print(os.path.join(os.path.dirname(importlib.util.find_spec('xgboost').origin),'lib','libxgboost.dylib'))"); \
	otool -l "$$L" | grep -q '../../torch/lib' || install_name_tool -add_rpath @loader_path/../../torch/lib "$$L"; \
	codesign --force -s - "$$L"; \
	$(PYTHON) -c "import xgboost; print('xgboost', xgboost.__version__, 'loads OK')"

# Quick end-to-end run on 1% of the data with tiny settings (a few minutes).
# Stops at the first failing step. Run this before any long real run.
check:
	$(PYTHON) -m pytest -q
	$(PYTHON) -m aml_ids.db --profile
	SAMPLE_FRAC=0.01 SMOKE=1 $(PYTHON) -m aml_ids.train
	SAMPLE_FRAC=0.01 SMOKE=1 $(PYTHON) -m aml_ids.attack
	SAMPLE_FRAC=0.01 SMOKE=1 $(PYTHON) -m aml_ids.defend
	@echo "CHECK PASSED: every pipeline step ran without errors"
