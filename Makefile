PY=python3
PIP=pip3

.PHONY: deps api test init load-fixtures skybet-discovery

deps:
	$(PY) -m pip install --break-system-packages -r requirements.txt

init:
	PYTHONPATH=src $(PY) -m rvf.scripts.init_db

api:
	PYTHONPATH=src uvicorn rvf.api.main:app --reload --host 0.0.0.0 --port 8000

test:
	pytest -q

load-fixtures:
	PYTHONPATH=src $(PY) -c "import asyncio; from rvf.workers.sofascore_loader import load_upcoming; print(asyncio.run(load_upcoming()))"

skybet-discovery:
	PYTHONPATH=src $(PY) -m rvf.workers.skybet_discovery