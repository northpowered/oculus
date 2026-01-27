# Configuration
OPERATOR_NAME ?= oculus-operator
OPERATOR_NAMESPACE ?= oculus-operator
OPERATOR_IMAGE ?= oculus-operator
OPERATOR_TAG ?= latest
OPERATOR_REGISTRY ?= northpowered
K8S_DIR ?= k8s
CERT_DIR ?= ./certs
WEBHOOK_SCRIPT ?= scripts/generate-webhook-certs.sh

# Full image name (with registry if provided)
ifeq ($(OPERATOR_REGISTRY),)
	FULL_IMAGE_NAME := $(OPERATOR_IMAGE):$(OPERATOR_TAG)
else
	FULL_IMAGE_NAME := $(OPERATOR_REGISTRY)/$(OPERATOR_IMAGE):$(OPERATOR_TAG)
endif

.PHONY: help build build-push deploy deploy-crds deploy-operator generate-certs \
	undeploy undeploy-operator undeploy-crds status logs logs-follow \
	clean clean-certs test test-coverage test-unit test-webhook \
	install install-prod update export-requirements format lint

# Default target
.DEFAULT_GOAL := help

##@ Help

help: ## Display this help message
	@echo "Oculus Operator Makefile"
	@echo ""
	@echo "Usage: make [target]"
	@echo ""
	@echo "Configuration:"
	@echo "  OPERATOR_IMAGE=$(OPERATOR_IMAGE)        - Docker image name"
	@echo "  OPERATOR_TAG=$(OPERATOR_TAG)            - Docker image tag"
	@echo "  OPERATOR_REGISTRY=$(OPERATOR_REGISTRY)  - Docker registry (optional)"
	@echo "  OPERATOR_NAMESPACE=$(OPERATOR_NAMESPACE) - Kubernetes namespace"
	@echo ""
	@echo "Targets:"
	@awk 'BEGIN {FS = ":.*##"; printf "\n"} /^[a-zA-Z_-]+:.*?##/ { printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2 } /^##@/ { printf "\n\033[1m%s\033[0m\n", substr($$0, 5) } ' $(MAKEFILE_LIST)

##@ Build

build: ## Build operator Docker image
	@echo "Building Docker image: $(FULL_IMAGE_NAME)"
	docker build -t $(FULL_IMAGE_NAME) . --no-cache

build-push: build ## Build and push operator Docker image to registry
	@if [ -z "$(OPERATOR_REGISTRY)" ]; then \
		echo "Error: OPERATOR_REGISTRY must be set to push image"; \
		exit 1; \
	fi
	@echo "Pushing Docker image: $(FULL_IMAGE_NAME)"
	docker push $(FULL_IMAGE_NAME)

##@ Deployment

recreate-local-deployment: ## Recreate local deployment
	@echo "Recreating local deployment"
	kubectx  k3d-local-01
	make build-push
	-kubectl -n oculus-operator delete oculusplatform oculus-local
	-kubectl delete ns oculus-01
	make deploy-local
	kubectl rollout restart deployment oculus-operator -n oculus-operator
	kubectl apply -f ../examples/tests/oculus-platform.yaml -n oculus-operator

deploy-local: ## Deploy in local k3d
	@echo "Deploying in local k3d"
	kubectx  k3d-local-01
	helm upgrade --install oculus-operator ../helm/oculus-operator -n oculus-operator --create-namespace

deploy: deploy-crds generate-certs deploy-operator ## Deploy operator and CRDs (full deployment)
	@echo "Deployment complete!"
	@echo "Check status with: make status"

deploy-crds: ## Deploy Custom Resource Definitions
	@echo "Deploying CRDs..."
	kubectl apply -f $(K8S_DIR)/crd.yaml
	@echo "Waiting for CRDs to be established..."
	kubectl wait --for=condition=established --timeout=60s crd oculusplatforms.oculus.io || true
	kubectl wait --for=condition=established --timeout=60s crd tenants.oculus.io || true
	@echo "CRDs deployed successfully"

deploy-operator: ## Deploy operator (assumes CRDs are already deployed)
	@echo "Deploying operator..."
	@if [ -n "$(OPERATOR_REGISTRY)" ]; then \
		echo "Updating image to $(FULL_IMAGE_NAME) in deployment..."; \
		kubectl set image deployment/$(OPERATOR_NAME) operator=$(FULL_IMAGE_NAME) -n $(OPERATOR_NAMESPACE) --dry-run=client -o yaml | \
		kubectl apply -f - || true; \
	fi
	kubectl apply -k $(K8S_DIR)/
	@echo "Waiting for operator to be ready..."
	kubectl wait --for=condition=available --timeout=120s deployment/$(OPERATOR_NAME) -n $(OPERATOR_NAMESPACE) || true
	@echo "Operator deployed successfully"

generate-certs: ## Generate webhook certificates (if not using cert-manager)
	@if [ ! -f "$(WEBHOOK_SCRIPT)" ]; then \
		echo "Error: Webhook certificate script not found at $(WEBHOOK_SCRIPT)"; \
		exit 1; \
	fi
	@if [ ! -x "$(WEBHOOK_SCRIPT)" ]; then \
		chmod +x $(WEBHOOK_SCRIPT); \
	fi
	@echo "Generating webhook certificates..."
	@$(WEBHOOK_SCRIPT)
	@echo "Webhook certificates generated"

##@ Undeployment

undeploy: undeploy-operator undeploy-crds ## Undeploy operator and CRDs (full cleanup)
	@echo "Undeployment complete!"

undeploy-operator: ## Undeploy operator (keeps CRDs)
	@echo "Undeploying operator..."
	kubectl delete -k $(K8S_DIR)/ --ignore-not-found=true
	@echo "Operator undeployed"

undeploy-crds: ## Undeploy CRDs (WARNING: This will delete all custom resources)
	@echo "WARNING: This will delete all OculusPlatform and Tenant resources!"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		kubectl delete -f $(K8S_DIR)/crd.yaml --ignore-not-found=true; \
		echo "CRDs undeployed"; \
	else \
		echo "Cancelled"; \
	fi

##@ Status & Debugging

status: ## Check operator deployment status
	@echo "=== Operator Deployment Status ==="
	@echo ""
	@echo "Namespace:"
	@kubectl get namespace $(OPERATOR_NAMESPACE) 2>/dev/null || echo "  Namespace not found"
	@echo ""
	@echo "Deployment:"
	@kubectl get deployment $(OPERATOR_NAME) -n $(OPERATOR_NAMESPACE) 2>/dev/null || echo "  Deployment not found"
	@echo ""
	@echo "Pods:"
	@kubectl get pods -n $(OPERATOR_NAMESPACE) -l app=$(OPERATOR_NAME) 2>/dev/null || echo "  No pods found"
	@echo ""
	@echo "Services:"
	@kubectl get services -n $(OPERATOR_NAMESPACE) 2>/dev/null || echo "  No services found"
	@echo ""
	@echo "CRDs:"
	@kubectl get crd | grep oculus.io || echo "  No CRDs found"
	@echo ""
	@echo "Webhook Configurations:"
	@kubectl get validatingwebhookconfiguration | grep oculus || echo "  No webhooks found"

logs: ## View operator logs
	@kubectl logs -n $(OPERATOR_NAMESPACE) -l app=$(OPERATOR_NAME) --tail=100

logs-follow: ## Follow operator logs
	@kubectl logs -n $(OPERATOR_NAMESPACE) -l app=$(OPERATOR_NAME) -f

##@ Testing

test: ## Run all tests
	uv run pytest tests/ -v

test-coverage: ## Run tests with coverage report
	uv run pytest tests/ --cov=oculus_operator --cov-report=term-missing --cov-report=html

test-unit: ## Run only unit tests
	uv run pytest tests/ -m unit -v

test-webhook: ## Run only webhook tests
	uv run pytest tests/ -m webhook -v

##@ Development

install: ## Install dependencies (including dev dependencies)
	uv sync

install-prod: ## Install dependencies without dev dependencies
	uv sync --no-dev

update: ## Update dependencies
	uv lock --upgrade

export-requirements: ## Export requirements.txt (for compatibility)
	uv pip compile pyproject.toml -o requirements.txt

format: ## Format code with black and isort
	uv run black oculus_operator/
	uv run isort oculus_operator/

lint: ## Lint code with flake8 and mypy
	uv run flake8 oculus_operator/
	uv run mypy oculus_operator/

##@ Cleanup

clean: clean-certs ## Clean Python artifacts and certificates
	find . -type d -name __pycache__ -exec rm -r {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -r {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -r {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -r {} + 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -r {} + 2>/dev/null || true

clean-certs: ## Clean generated webhook certificates
	@if [ -d "$(CERT_DIR)" ]; then \
		echo "Removing certificate directory: $(CERT_DIR)"; \
		rm -rf $(CERT_DIR); \
	fi

