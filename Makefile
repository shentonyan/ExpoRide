.PHONY: setup test lint typecheck demo dashboard build clean

setup:
	python -m pip install -r requirements-dev.txt
	python -m pip install -e .
	cd dashboard && npm ci

test:
	python -m pytest tests -q
	cd dashboard && npm test

lint:
	python -m ruff check src tests scripts
	cd dashboard && npm run lint

typecheck:
	python -m mypy src

demo:
	python scripts/run_all.py
	python scripts/check_public_artifact.py

dashboard:
	cd dashboard && npm run dev

build:
	python scripts/run_all.py
	cd dashboard && npm run build

clean:
	rm -rf outputs dashboard/dist .pytest_cache .ruff_cache .mypy_cache
