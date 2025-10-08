.PHONY: up down lint type unit integration build push helm-install helm-upgrade deploy perf eval gates

up:
	docker compose -f infra/docker/docker-compose.yml up --build -d
down:
	docker compose -f infra/docker/docker-compose.yml down -v

lint:
	ruff check .
type:
	mypy --ignore-missing-imports .
unit:
	pytest -q tests/unit
integration:
	pytest -q tests/integration

build:
	for s in knowledge writer review orchestrator bff; do docker build -f Dockerfile.$$s -t yourrepo/$$s:latest .; done
push:
	for s in knowledge writer review orchestrator bff; do docker push yourrepo/$$s:latest; done

helm-install:
	helm upgrade --install graph-rag ./helm --namespace graph-rag --create-namespace
helm-upgrade:
	helm upgrade graph-rag ./helm -n graph-rag

deploy: build push helm-upgrade

perf:
	pytest -q tests/performance

eval:
	PYTHONPATH=. python eval/ci_checks.py

gates: lint type unit integration eval
