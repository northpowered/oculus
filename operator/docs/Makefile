# Oculus Operator Documentation Makefile
#
# Common tasks for documentation development and building

.PHONY: help serve build clean check-links deploy test

# Default target - show help
help:
	@echo "╔════════════════════════════════════════════╗"
	@echo "║   Oculus Operator Documentation Tasks      ║"
	@echo "╚════════════════════════════════════════════╝"
	@echo ""
	@echo "Available targets:"
	@echo ""
	@echo "  make serve        - Start local development server"
	@echo "  make build        - Build static documentation"
	@echo "  make clean        - Remove build artifacts"
	@echo "  make check-links  - Verify internal and external links"
	@echo "  make deploy       - Deploy to GitHub Pages"
	@echo "  make test         - Run all tests (build + link check)"
	@echo ""
	@echo "Examples:"
	@echo "  make serve                     # Default port 8000"
	@echo "  make serve PORT=8080           # Custom port"
	@echo "  make build                     # Build to ./site"
	@echo "  make build OUTPUT=docs-build   # Custom output dir"
	@echo ""

# Start development server
serve:
	@./scripts/serve-docs.sh $(PORT) $(HOST)

# Build static site
build:
	@./scripts/build-docs.sh $(OUTPUT)

# Clean build artifacts
clean:
	@echo "Cleaning build artifacts..."
	@rm -rf site
	@rm -rf __pycache__
	@rm -rf .pytest_cache
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@echo "✓ Cleaned"

# Check links
check-links:
	@./scripts/check-links.sh

# Deploy to GitHub Pages
deploy:
	@echo "Deploying to GitHub Pages..."
	@cd ../.. && uv run --group docs mkdocs gh-deploy --config-file operator/docs/mkdocs.yml
	@echo "✓ Deployed"

# Run all tests
test: build check-links
	@echo ""
	@echo "╔════════════════════════════════════════════╗"
	@echo "║  ✓ All tests passed!                      ║"
	@echo "╚════════════════════════════════════════════╝"

