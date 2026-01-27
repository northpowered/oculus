.PHONY: help build push deploy deploy-alloy undeploy test clean

# Configuration
REGISTRY ?= northpowered
IMAGE_NAME ?= loadgenerator
IMAGE_TAG ?= latest
NAMESPACE ?= loadgen-test
RELEASE_NAME ?= loadgen
ALLOY_RELEASE_NAME ?= alloy

# Full image name
IMAGE = $(REGISTRY)/$(IMAGE_NAME):$(IMAGE_TAG)

help: ## Show this help message
	@echo "Available targets:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-20s %s\n", $$1, $$2}'

build: ## Build the Docker image
	@echo "Building image: $(IMAGE)"
	docker build -t $(IMAGE) .
	@echo "✓ Image built successfully"

push: ## Push the Docker image to registry
	@echo "Pushing image: $(IMAGE)"
	docker push $(IMAGE)
	@echo "✓ Image pushed successfully"

build-push: build push ## Build and push the Docker image

create-namespace: ## Create the Kubernetes namespace
	@kubectl get namespace $(NAMESPACE) > /dev/null 2>&1 || \
		(kubectl create namespace $(NAMESPACE) && echo "✓ Namespace $(NAMESPACE) created")

deploy: create-namespace ## Deploy the load generator
	@echo "Deploying load generator to namespace: $(NAMESPACE)"
	helm upgrade --install $(RELEASE_NAME) ./helm/loadgenerator \
		--namespace $(NAMESPACE) \
		--set image.repository=$(REGISTRY)/$(IMAGE_NAME) \
		--set image.tag=$(IMAGE_TAG) \
		--wait
	@echo "✓ Load generator deployed"

deploy-alloy: create-namespace ## Deploy the Alloy agent
	@echo "Deploying Alloy agent to namespace: $(NAMESPACE)"
	helm upgrade --install $(ALLOY_RELEASE_NAME) ./helm/alloy-agent \
		--namespace $(NAMESPACE) \
		--wait
	@echo "✓ Alloy agent deployed"

deploy-all: build push deploy deploy-alloy ## Build, push, and deploy everything
	@echo "✓ Complete deployment finished"

undeploy: ## Uninstall the load generator
	@echo "Uninstalling load generator from namespace: $(NAMESPACE)"
	helm uninstall $(RELEASE_NAME) --namespace $(NAMESPACE) 2>/dev/null || true
	@echo "✓ Load generator uninstalled"

undeploy-alloy: ## Uninstall the Alloy agent
	@echo "Uninstalling Alloy agent from namespace: $(NAMESPACE)"
	helm uninstall $(ALLOY_RELEASE_NAME) --namespace $(NAMESPACE) 2>/dev/null || true
	@echo "✓ Alloy agent uninstalled"

undeploy-all: undeploy undeploy-alloy ## Uninstall everything
	@echo "✓ Complete uninstall finished"

delete-namespace: undeploy-all ## Delete the namespace
	@echo "Deleting namespace: $(NAMESPACE)"
	kubectl delete namespace $(NAMESPACE) 2>/dev/null || true
	@echo "✓ Namespace deleted"

status: ## Show deployment status
	@echo "=== Pods in $(NAMESPACE) ==="
	@kubectl get pods -n $(NAMESPACE) -o wide 2>/dev/null || echo "No pods found"
	@echo ""
	@echo "=== Services in $(NAMESPACE) ==="
	@kubectl get svc -n $(NAMESPACE) 2>/dev/null || echo "No services found"

logs: ## Show load generator logs
	@kubectl logs -n $(NAMESPACE) -l app.kubernetes.io/name=loadgenerator -f

logs-alloy: ## Show Alloy agent logs
	@kubectl logs -n $(NAMESPACE) -l app.kubernetes.io/name=alloy-agent -f

port-forward: ## Port-forward to load generator (8000)
	@echo "Port-forwarding to load generator on http://localhost:8000"
	@kubectl port-forward -n $(NAMESPACE) svc/$(RELEASE_NAME)-loadgenerator 8000:8000

port-forward-alloy: ## Port-forward to Alloy UI (12345)
	@echo "Port-forwarding to Alloy UI on http://localhost:12345"
	@kubectl port-forward -n $(NAMESPACE) svc/$(ALLOY_RELEASE_NAME)-alloy-agent 12345:12345

test: ## Test the load generator endpoints
	@echo "Testing load generator endpoints..."
	@curl -s http://localhost:8000/health | jq . || echo "Error: Make sure port-forward is running"
	@echo ""
	@curl -s http://localhost:8000/metrics | head -20

clean: ## Clean local build artifacts
	@echo "Cleaning build artifacts..."
	@find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@find . -type f -name "*.pyo" -delete 2>/dev/null || true
	@find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	@echo "✓ Cleaned"

dev: ## Run the load generator locally
	@echo "Starting load generator locally..."
	@cd app && uv pip install -r pyproject.toml && python main.py

# Quick deployment for local development
quick-deploy: build deploy deploy-alloy status ## Quick local deployment
	@echo "✓ Quick deployment complete. Use 'make port-forward' to access the app"
