.PHONY: ingest profile train attack defend dashboard test

ingest:
	python -m aml_ids.ingest

profile:
	python -m aml_ids.db --profile

train:
	python -m aml_ids.train

attack:
	python -m aml_ids.attack

defend:
	python -m aml_ids.defend

dashboard:
	streamlit run app/dashboard.py

test:
	pytest -q
