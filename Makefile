.PHONY: install data kaggle-data train test run docker clean

PYTHON ?= python3
UV_CACHE_DIR ?= .uv-cache
MPLCONFIGDIR ?= .matplotlib-cache

install:
	UV_CACHE_DIR=$(UV_CACHE_DIR) uv sync --group dev
	cd frontend && npm install

data:
	UV_CACHE_DIR=$(UV_CACHE_DIR) uv run python scripts/generate_sample_cur.py

kaggle-data:
	UV_CACHE_DIR=$(UV_CACHE_DIR) uv run python scripts/normalize_kaggle_cloud_budget.py --input $(INPUT) --output data/samples/aws_cur_sample.csv --provider AWS

train:
	UV_CACHE_DIR=$(UV_CACHE_DIR) MPLCONFIGDIR=$(MPLCONFIGDIR) uv run python scripts/train.py --cur data/samples/aws_cur_sample.csv --horizon 60

test:
	UV_CACHE_DIR=$(UV_CACHE_DIR) uv run pytest backend

run-backend:
	UV_CACHE_DIR=$(UV_CACHE_DIR) MPLCONFIGDIR=../$(MPLCONFIGDIR) uv run --directory backend uvicorn app.main:app --reload --port 8000

run-frontend:
	cd frontend && npm run dev

run-mlflow:
	UV_CACHE_DIR=$(UV_CACHE_DIR) MPLCONFIGDIR=$(MPLCONFIGDIR) uv run mlflow server --host 0.0.0.0 --port 5000 --backend-store-uri file:./mlflow

docker:
	docker-compose up --build

clean:
	rm -rf backend/app/ml/artifacts/*.joblib data/processed/*.csv mlflow/*
