# ============================================================================
# MCP Graph-RAG Makefile
# Multi-Agent MCP Stack for Regulatory & Contract Analysis
# Author: Ruslan Magana (https://ruslanmv.com)
# ============================================================================

.DEFAULT_GOAL := help
SHELL := /bin/bash

# ============================================================================
# Colors for pretty output
# ============================================================================
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[0;33m
RED := \033[0;31m
NC := \033[0m # No Color

# ============================================================================
# Project Variables
# ============================================================================
PROJECT_NAME := mcp-graph-rag
PYTHON := python3
UV := uv
DOCKER_COMPOSE := docker compose
DOCKER_COMPOSE_FILE := infra/docker/docker-compose.yml
HELM_CHART := infra/helm
K8S_NAMESPACE := graph-rag
DOCKER_REGISTRY := yourrepo

# Service names
SERVICES := knowledge writer review orchestrator web-bff

# Directories
SRC_DIRS := apps libs eval validation
TEST_DIR := tests
DOCS_DIR := docs

# ============================================================================
# Help Target - Self-Documenting Makefile
# ============================================================================
.PHONY: help
help: ## Show this help message
	@echo -e "$(BLUE)════════════════════════════════════════════════════════════════$(NC)"
	@echo -e "$(GREEN)  MCP Graph-RAG - Production-Ready Makefile$(NC)"
	@echo -e "$(GREEN)  Author: Ruslan Magana (https://ruslanmv.com)$(NC)"
	@echo -e "$(BLUE)════════════════════════════════════════════════════════════════$(NC)"
	@echo ""
	@echo -e "$(YELLOW)Available targets:$(NC)"
	@echo ""
	@awk 'BEGIN {FS = ":.*##"; printf ""} \
		/^[a-zA-Z_-]+:.*?##/ { \
			printf "  $(GREEN)%-25s$(NC) %s\n", $$1, $$2 \
		} \
		/^##@/ { \
			printf "\n$(BLUE)%s$(NC)\n", substr($$0, 5) \
		}' $(MAKEFILE_LIST)
	@echo ""

# ============================================================================
##@ Environment Setup
# ============================================================================

.PHONY: install
install: ## Install all dependencies using uv
	@echo -e "$(BLUE)Installing dependencies with uv...$(NC)"
	@if ! command -v $(UV) &> /dev/null; then \
		echo -e "$(RED)Error: uv not found. Install with: curl -LsSf https://astral.sh/uv/install.sh | sh$(NC)"; \
		exit 1; \
	fi
	$(UV) sync --all-extras
	@echo -e "$(GREEN)✓ Dependencies installed successfully$(NC)"

.PHONY: install-dev
install-dev: ## Install development dependencies
	@echo -e "$(BLUE)Installing development dependencies...$(NC)"
	$(UV) sync --extra dev
	@echo -e "$(GREEN)✓ Development dependencies installed$(NC)"

.PHONY: install-prod
install-prod: ## Install production dependencies only
	@echo -e "$(BLUE)Installing production dependencies...$(NC)"
	$(UV) sync --no-dev
	@echo -e "$(GREEN)✓ Production dependencies installed$(NC)"

.PHONY: install-all
install-all: ## Install all dependencies including dev, eval, and docs
	@echo -e "$(BLUE)Installing all dependencies...$(NC)"
	$(UV) sync --extra all
	@echo -e "$(GREEN)✓ All dependencies installed$(NC)"

.PHONY: setup
setup: install pre-commit-install ## Complete environment setup
	@echo -e "$(GREEN)✓ Environment setup complete$(NC)"

.PHONY: pre-commit-install
pre-commit-install: ## Install pre-commit hooks
	@echo -e "$(BLUE)Installing pre-commit hooks...$(NC)"
	pre-commit install
	@echo -e "$(GREEN)✓ Pre-commit hooks installed$(NC)"

# ============================================================================
##@ Code Quality
# ============================================================================

.PHONY: format
format: ## Format code with ruff and black
	@echo -e "$(BLUE)Formatting code...$(NC)"
	ruff format $(SRC_DIRS)
	black $(SRC_DIRS)
	isort $(SRC_DIRS)
	@echo -e "$(GREEN)✓ Code formatted$(NC)"

.PHONY: lint
lint: ## Run linters (ruff)
	@echo -e "$(BLUE)Running linters...$(NC)"
	ruff check $(SRC_DIRS)
	@echo -e "$(GREEN)✓ Linting complete$(NC)"

.PHONY: lint-fix
lint-fix: ## Auto-fix linting issues
	@echo -e "$(BLUE)Auto-fixing linting issues...$(NC)"
	ruff check --fix $(SRC_DIRS)
	@echo -e "$(GREEN)✓ Linting issues fixed$(NC)"

.PHONY: type
type: ## Run type checking with mypy
	@echo -e "$(BLUE)Running type checks...$(NC)"
	mypy $(SRC_DIRS)
	@echo -e "$(GREEN)✓ Type checking complete$(NC)"

.PHONY: check
check: format lint type ## Run all code quality checks
	@echo -e "$(GREEN)✓ All code quality checks passed$(NC)"

# ============================================================================
##@ Testing
# ============================================================================

.PHONY: test
test: ## Run all tests
	@echo -e "$(BLUE)Running all tests...$(NC)"
	pytest
	@echo -e "$(GREEN)✓ All tests passed$(NC)"

.PHONY: test-unit
test-unit: ## Run unit tests only
	@echo -e "$(BLUE)Running unit tests...$(NC)"
	pytest -m unit $(TEST_DIR)/unit
	@echo -e "$(GREEN)✓ Unit tests passed$(NC)"

.PHONY: test-integration
test-integration: ## Run integration tests
	@echo -e "$(BLUE)Running integration tests...$(NC)"
	pytest -m integration $(TEST_DIR)/integration
	@echo -e "$(GREEN)✓ Integration tests passed$(NC)"

.PHONY: test-e2e
test-e2e: ## Run end-to-end tests
	@echo -e "$(BLUE)Running end-to-end tests...$(NC)"
	pytest -m e2e $(TEST_DIR)/integration
	@echo -e "$(GREEN)✓ End-to-end tests passed$(NC)"

.PHONY: test-performance
test-performance: ## Run performance tests
	@echo -e "$(BLUE)Running performance tests...$(NC)"
	pytest -m performance $(TEST_DIR)/performance
	@echo -e "$(GREEN)✓ Performance tests passed$(NC)"

.PHONY: test-regression
test-regression: ## Run regression tests
	@echo -e "$(BLUE)Running regression tests...$(NC)"
	pytest -m regression $(TEST_DIR)/regression
	@echo -e "$(GREEN)✓ Regression tests passed$(NC)"

.PHONY: test-cov
test-cov: ## Run tests with coverage report
	@echo -e "$(BLUE)Running tests with coverage...$(NC)"
	pytest --cov --cov-report=html --cov-report=term
	@echo -e "$(GREEN)✓ Coverage report generated in htmlcov/$(NC)"

.PHONY: test-watch
test-watch: ## Run tests in watch mode
	@echo -e "$(BLUE)Running tests in watch mode...$(NC)"
	pytest-watch

# ============================================================================
##@ RAG Evaluation
# ============================================================================

.PHONY: eval
eval: ## Run RAG evaluation with CI gates
	@echo -e "$(BLUE)Running RAG evaluation...$(NC)"
	PYTHONPATH=. $(PYTHON) eval/ci_checks.py
	@echo -e "$(GREEN)✓ RAG evaluation complete$(NC)"

.PHONY: eval-ragas
eval-ragas: ## Run RAGAS evaluation
	@echo -e "$(BLUE)Running RAGAS evaluation...$(NC)"
	PYTHONPATH=. $(PYTHON) eval/ragas_trulens_eval.py
	@echo -e "$(GREEN)✓ RAGAS evaluation complete$(NC)"

# ============================================================================
##@ Docker - Local Development
# ============================================================================

.PHONY: up
up: ## Start all services with Docker Compose
	@echo -e "$(BLUE)Starting Docker services...$(NC)"
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) up --build -d
	@echo -e "$(GREEN)✓ Services started$(NC)"
	@echo -e "$(YELLOW)Access points:$(NC)"
	@echo -e "  UI:          http://localhost:5173"
	@echo -e "  BFF:         http://localhost:8020"
	@echo -e "  Orchestrator: http://localhost:8010"
	@echo -e "  Knowledge:   http://localhost:8001"
	@echo -e "  Writer:      http://localhost:8002"
	@echo -e "  Review:      http://localhost:8003"
	@echo -e "  Neo4j:       http://localhost:7474"
	@echo -e "  Qdrant:      http://localhost:6333"
	@echo -e "  MinIO:       http://localhost:9001"

.PHONY: down
down: ## Stop all Docker services
	@echo -e "$(BLUE)Stopping Docker services...$(NC)"
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) down -v
	@echo -e "$(GREEN)✓ Services stopped$(NC)"

.PHONY: restart
restart: down up ## Restart all Docker services

.PHONY: logs
logs: ## Show Docker logs
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) logs -f

.PHONY: ps
ps: ## Show running Docker containers
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) ps

.PHONY: clean-docker
clean-docker: ## Clean up Docker resources
	@echo -e "$(BLUE)Cleaning Docker resources...$(NC)"
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) down -v --remove-orphans
	docker system prune -f
	@echo -e "$(GREEN)✓ Docker resources cleaned$(NC)"

# ============================================================================
##@ Docker - Build & Push
# ============================================================================

.PHONY: build-images
build-images: ## Build all Docker images
	@echo -e "$(BLUE)Building Docker images...$(NC)"
	@for service in $(SERVICES); do \
		echo -e "$(YELLOW)Building $$service...$(NC)"; \
		docker build -f Dockerfile.$$service -t $(DOCKER_REGISTRY)/$$service:latest .; \
	done
	@echo -e "$(GREEN)✓ All images built$(NC)"

.PHONY: push-images
push-images: ## Push all Docker images to registry
	@echo -e "$(BLUE)Pushing Docker images...$(NC)"
	@for service in $(SERVICES); do \
		echo -e "$(YELLOW)Pushing $$service...$(NC)"; \
		docker push $(DOCKER_REGISTRY)/$$service:latest; \
	done
	@echo -e "$(GREEN)✓ All images pushed$(NC)"

.PHONY: build-and-push
build-and-push: build-images push-images ## Build and push all images

# ============================================================================
##@ Kubernetes Deployment
# ============================================================================

.PHONY: k8s-deploy
k8s-deploy: ## Deploy to Kubernetes using kubectl
	@echo -e "$(BLUE)Deploying to Kubernetes...$(NC)"
	kubectl apply -f infra/k8s/ -n $(K8S_NAMESPACE)
	@echo -e "$(GREEN)✓ Deployed to Kubernetes$(NC)"

.PHONY: helm-install
helm-install: ## Install Helm chart
	@echo -e "$(BLUE)Installing Helm chart...$(NC)"
	helm upgrade --install $(PROJECT_NAME) $(HELM_CHART) \
		--namespace $(K8S_NAMESPACE) \
		--create-namespace
	@echo -e "$(GREEN)✓ Helm chart installed$(NC)"

.PHONY: helm-upgrade
helm-upgrade: ## Upgrade Helm chart
	@echo -e "$(BLUE)Upgrading Helm chart...$(NC)"
	helm upgrade $(PROJECT_NAME) $(HELM_CHART) -n $(K8S_NAMESPACE)
	@echo -e "$(GREEN)✓ Helm chart upgraded$(NC)"

.PHONY: helm-uninstall
helm-uninstall: ## Uninstall Helm chart
	@echo -e "$(BLUE)Uninstalling Helm chart...$(NC)"
	helm uninstall $(PROJECT_NAME) -n $(K8S_NAMESPACE)
	@echo -e "$(GREEN)✓ Helm chart uninstalled$(NC)"

.PHONY: k8s-status
k8s-status: ## Show Kubernetes deployment status
	kubectl get all -n $(K8S_NAMESPACE)

# ============================================================================
##@ Ingestion
# ============================================================================

.PHONY: ingest
ingest: ## Run ingestion pipeline
	@echo -e "$(BLUE)Running ingestion pipeline...$(NC)"
	PYTHONPATH=. $(PYTHON) apps/ingestion/run_once.py
	@echo -e "$(GREEN)✓ Ingestion complete$(NC)"

.PHONY: seed-demo
seed-demo: ## Seed demo data
	@echo -e "$(BLUE)Seeding demo data...$(NC)"
	bash scripts/seed_demo.sh
	@echo -e "$(GREEN)✓ Demo data seeded$(NC)"

# ============================================================================
##@ Cleaning
# ============================================================================

.PHONY: clean
clean: ## Clean build artifacts and cache
	@echo -e "$(BLUE)Cleaning build artifacts...$(NC)"
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	rm -rf build dist htmlcov .coverage coverage.xml
	@echo -e "$(GREEN)✓ Cleaned build artifacts$(NC)"

.PHONY: clean-all
clean-all: clean clean-docker ## Clean everything including Docker

# ============================================================================
##@ Documentation
# ============================================================================

.PHONY: docs-serve
docs-serve: ## Serve documentation locally
	@echo -e "$(BLUE)Serving documentation...$(NC)"
	mkdocs serve

.PHONY: docs-build
docs-build: ## Build documentation
	@echo -e "$(BLUE)Building documentation...$(NC)"
	mkdocs build
	@echo -e "$(GREEN)✓ Documentation built in site/$(NC)"

.PHONY: docs-deploy
docs-deploy: ## Deploy documentation to GitHub Pages
	@echo -e "$(BLUE)Deploying documentation...$(NC)"
	mkdocs gh-deploy
	@echo -e "$(GREEN)✓ Documentation deployed$(NC)"

# ============================================================================
##@ CI/CD Gates
# ============================================================================

.PHONY: ci-check
ci-check: check test-unit test-integration eval ## Run all CI checks
	@echo -e "$(GREEN)✓ All CI checks passed$(NC)"

.PHONY: pre-commit
pre-commit: format lint type ## Run pre-commit checks
	@echo -e "$(GREEN)✓ Pre-commit checks passed$(NC)"

.PHONY: gates
gates: lint type test-unit test-integration eval ## Run quality gates
	@echo -e "$(GREEN)✓ All quality gates passed$(NC)"

# ============================================================================
##@ Utilities
# ============================================================================

.PHONY: version
version: ## Show version information
	@echo -e "$(BLUE)Version Information:$(NC)"
	@echo -e "  Project:  $(PROJECT_NAME)"
	@echo -e "  Python:   $$($(PYTHON) --version)"
	@echo -e "  UV:       $$($(UV) --version 2>/dev/null || echo 'not installed')"
	@echo -e "  Docker:   $$(docker --version)"
	@echo -e "  Compose:  $$(docker compose version)"

.PHONY: requirements
requirements: ## Generate requirements.txt from pyproject.toml
	@echo -e "$(BLUE)Generating requirements.txt...$(NC)"
	$(UV) pip compile pyproject.toml -o requirements.txt
	@echo -e "$(GREEN)✓ requirements.txt generated$(NC)"

.PHONY: update-deps
update-deps: ## Update all dependencies
	@echo -e "$(BLUE)Updating dependencies...$(NC)"
	$(UV) sync --upgrade
	@echo -e "$(GREEN)✓ Dependencies updated$(NC)"

.PHONY: security-check
security-check: ## Run security checks
	@echo -e "$(BLUE)Running security checks...$(NC)"
	bandit -r $(SRC_DIRS) -ll
	@echo -e "$(GREEN)✓ Security checks complete$(NC)"

# ============================================================================
##@ Development
# ============================================================================

.PHONY: shell
shell: ## Start Python shell with project context
	@echo -e "$(BLUE)Starting Python shell...$(NC)"
	PYTHONPATH=. $(PYTHON) -i -c "import sys; sys.path.insert(0, '.')"

.PHONY: notebook
notebook: ## Start Jupyter notebook
	@echo -e "$(BLUE)Starting Jupyter notebook...$(NC)"
	jupyter notebook

.PHONY: watch
watch: ## Watch for changes and run tests
	@echo -e "$(BLUE)Watching for changes...$(NC)"
	pytest-watch

# ============================================================================
# Phony targets
# ============================================================================
.PHONY: all
all: help
