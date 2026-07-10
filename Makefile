.PHONY: install test run-api
install:
	pip install -r requirements.txt
test:
	pytest -q
run-api:
	OPSFORGE_API_KEY=dev-secret-key OPSFORGE_DB_PATH=./data/opsforge.db python -m opsforge.api
