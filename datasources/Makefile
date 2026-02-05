# Makefile for Oculus Grafana Plugins
# Builds individual datasource plugin containers for initContainer deployment

# Image registry configuration
IMAGE_REGISTRY ?= northpowered
IMAGE_TAG ?= latest

# Plugin definitions: PLUGIN_DIR:PLUGIN_NAME
# Add new plugins here as dir:name pairs
PLUGINS = metrics:oculus-metrics-datasource

# Node configuration
NODE_VERSION = 20

.PHONY: all build clean help \
        docker-build docker-push docker-build-push \
        ci-build ci-publish \
        $(foreach p,$(PLUGINS),build-$(firstword $(subst :, ,$(p)))) \
        $(foreach p,$(PLUGINS),docker-build-$(firstword $(subst :, ,$(p)))) \
        $(foreach p,$(PLUGINS),docker-push-$(firstword $(subst :, ,$(p))))

# Default target
all: build docker-build

## help: Show this help message
help:
	@echo "Oculus Grafana Plugins Build System"
	@echo ""
	@echo "Usage: make [target]"
	@echo ""
	@echo "Targets:"
	@echo "  all                    Build all plugins and Docker images (default)"
	@echo "  build                  Build all plugins locally"
	@echo "  clean                  Remove build artifacts"
	@echo "  docker-build           Build all Docker images"
	@echo "  docker-push            Push all Docker images to registry"
	@echo "  docker-build-push      Build and push all Docker images"
	@echo ""
	@echo "Per-plugin targets (replace PLUGIN with: metrics):"
	@echo "  build-PLUGIN           Build specific plugin locally"
	@echo "  docker-build-PLUGIN    Build Docker image for specific plugin"
	@echo "  docker-push-PLUGIN     Push Docker image for specific plugin"
	@echo ""
	@echo "Variables:"
	@echo "  IMAGE_REGISTRY    Docker image registry (default: ghcr.io/oculus)"
	@echo "  IMAGE_TAG         Docker image tag (default: latest)"
	@echo ""
	@echo "Examples:"
	@echo "  make build"
	@echo "  make docker-build IMAGE_TAG=v1.0.0"
	@echo "  make docker-build-metrics"
	@echo "  make docker-push IMAGE_REGISTRY=myregistry.io IMAGE_TAG=v1.0.0"
	@echo ""
	@echo "Configured plugins:"
	@$(foreach p,$(PLUGINS),echo "  - $(firstword $(subst :, ,$(p))) -> $(lastword $(subst :, ,$(p)))";)

## build: Build all plugins locally
build: $(foreach p,$(PLUGINS),build-$(firstword $(subst :, ,$(p))))

## Build individual plugin
define build_plugin_template
build-$(1):
	@echo "Building plugin: $(1)"
	cd $(1) && npm ci && npm run build
	@echo "Build complete: $(1)"
endef

$(foreach p,$(PLUGINS),$(eval $(call build_plugin_template,$(firstword $(subst :, ,$(p))))))

## clean: Remove build artifacts
clean:
	@echo "Cleaning build artifacts..."
	@$(foreach p,$(PLUGINS),rm -rf $(firstword $(subst :, ,$(p)))/dist $(firstword $(subst :, ,$(p)))/node_modules;)
	@echo "Clean complete"

## docker-build: Build all Docker images
docker-build: $(foreach p,$(PLUGINS),docker-build-$(firstword $(subst :, ,$(p))))

## Build individual plugin Docker image
define docker_build_template
docker-build-$(1):
	@echo "Building Docker image for plugin: $(1) ($(2))"
	docker build \
		--build-arg PLUGIN_DIR=$(1) \
		--build-arg PLUGIN_NAME=$(2) \
		-t $(IMAGE_REGISTRY)/$(2):$(IMAGE_TAG) \
		.
	@echo "Docker image built: $(IMAGE_REGISTRY)/$(2):$(IMAGE_TAG)"
endef

$(foreach p,$(PLUGINS),$(eval $(call docker_build_template,$(firstword $(subst :, ,$(p))),$(lastword $(subst :, ,$(p))))))

## docker-push: Push all Docker images to registry
docker-push: $(foreach p,$(PLUGINS),docker-push-$(firstword $(subst :, ,$(p))))

## Push individual plugin Docker image
define docker_push_template
docker-push-$(1):
	@echo "Pushing Docker image: $(IMAGE_REGISTRY)/$(2):$(IMAGE_TAG)"
	docker push $(IMAGE_REGISTRY)/$(2):$(IMAGE_TAG)
	@echo "Docker image pushed: $(IMAGE_REGISTRY)/$(2):$(IMAGE_TAG)"
endef

$(foreach p,$(PLUGINS),$(eval $(call docker_push_template,$(firstword $(subst :, ,$(p))),$(lastword $(subst :, ,$(p))))))

## docker-build-push: Build and push all Docker images
docker-build-push: docker-build docker-push

# CI/CD helper targets
## ci-build: Build for CI (clean build)
ci-build: clean build docker-build

## ci-publish: Build and publish for CI
ci-publish: ci-build docker-push

# Print image names (useful for CI)
.PHONY: print-images
print-images:
	@$(foreach p,$(PLUGINS),echo "$(IMAGE_REGISTRY)/$(lastword $(subst :, ,$(p))):$(IMAGE_TAG)";)
