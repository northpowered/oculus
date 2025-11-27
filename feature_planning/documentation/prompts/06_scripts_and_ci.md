# Agent Prompt: Create Documentation Scripts and CI Integration

## Objective

Create utility scripts for local documentation development, building, and optional CI integration for automated documentation builds.

## Context

You are setting up the tooling infrastructure for the Oculus Operator documentation to enable easy local development and automated builds.

## Current State

- Complete documentation exists in `operator/docs/`
- Basic `serve-docs.sh` script exists
- Need additional scripts and CI configuration

## Task

Create comprehensive documentation tooling including:
1. Finalize local serving script
2. Create build script
3. Create link checking script
4. Create optional CI workflow

## Requirements

### 1. Serve Script (scripts/serve-docs.sh)

Finalize the local development server script:

```bash
#!/bin/bash
#
# Oculus Operator Documentation - Local Development Server
#
# Usage:
#   ./scripts/serve-docs.sh [port] [host]
#
# Examples:
#   ./scripts/serve-docs.sh           # Serve on http://127.0.0.1:8000
#   ./scripts/serve-docs.sh 8080      # Serve on http://127.0.0.1:8080
#   ./scripts/serve-docs.sh 8000 0.0.0.0  # Serve on all interfaces
#

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DOCS_DIR="$(dirname "$SCRIPT_DIR")"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}╔════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║   Oculus Operator Documentation Server     ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════╝${NC}"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is required but not installed.${NC}"
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
echo -e "${GREEN}✓${NC} Python ${PYTHON_VERSION} found"

# Navigate to docs directory
cd "$DOCS_DIR"

# Create virtual environment if not exists
if [[ ! -d ".venv" ]]; then
    echo -e "${BLUE}Creating virtual environment...${NC}"
    python3 -m venv .venv
fi

# Activate virtual environment
source .venv/bin/activate
echo -e "${GREEN}✓${NC} Virtual environment activated"

# Install dependencies if needed
if ! python3 -c "import mkdocs_material" &> /dev/null 2>&1; then
    echo -e "${BLUE}Installing documentation dependencies...${NC}"
    pip install --quiet -r requirements-docs.txt
    echo -e "${GREEN}✓${NC} Dependencies installed"
else
    echo -e "${GREEN}✓${NC} Dependencies already installed"
fi

# Parse arguments
PORT=${1:-8000}
HOST=${2:-127.0.0.1}

echo ""
echo -e "${GREEN}Starting documentation server...${NC}"
echo -e "${GREEN}╔════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║  URL: http://${HOST}:${PORT}                   ${NC}"
echo -e "${GREEN}║                                            ║${NC}"
echo -e "${GREEN}║  Press Ctrl+C to stop                      ║${NC}"
echo -e "${GREEN}╚════════════════════════════════════════════╝${NC}"
echo ""

# Start server
mkdocs serve --dev-addr "${HOST}:${PORT}"
```

### 2. Build Script (scripts/build-docs.sh)

Create a script to build static documentation:

```bash
#!/bin/bash
#
# Oculus Operator Documentation - Build Script
#
# Usage:
#   ./scripts/build-docs.sh [output_dir]
#
# Examples:
#   ./scripts/build-docs.sh           # Build to ./site
#   ./scripts/build-docs.sh /tmp/docs # Build to /tmp/docs
#

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DOCS_DIR="$(dirname "$SCRIPT_DIR")"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}╔════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║   Oculus Operator Documentation Build      ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════╝${NC}"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is required but not installed.${NC}"
    exit 1
fi

# Navigate to docs directory
cd "$DOCS_DIR"

# Activate virtual environment if exists
if [[ -d ".venv" ]]; then
    source .venv/bin/activate
    echo -e "${GREEN}✓${NC} Virtual environment activated"
else
    # Install dependencies globally if no venv
    if ! python3 -c "import mkdocs_material" &> /dev/null 2>&1; then
        echo -e "${BLUE}Installing documentation dependencies...${NC}"
        pip install --quiet -r requirements-docs.txt
    fi
fi

# Parse arguments
OUTPUT_DIR=${1:-site}

echo -e "${BLUE}Building documentation...${NC}"
echo ""

# Clean previous build
if [[ -d "$OUTPUT_DIR" ]]; then
    rm -rf "$OUTPUT_DIR"
    echo -e "${GREEN}✓${NC} Cleaned previous build"
fi

# Build
if mkdocs build --site-dir "$OUTPUT_DIR" --strict; then
    echo ""
    echo -e "${GREEN}╔════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║  Build successful!                         ║${NC}"
    echo -e "${GREEN}║  Output: ${OUTPUT_DIR}                           ${NC}"
    echo -e "${GREEN}╚════════════════════════════════════════════╝${NC}"
    
    # Show size
    SIZE=$(du -sh "$OUTPUT_DIR" | cut -f1)
    echo ""
    echo -e "Total size: ${SIZE}"
    
    # Count files
    FILE_COUNT=$(find "$OUTPUT_DIR" -type f | wc -l | tr -d ' ')
    echo -e "Total files: ${FILE_COUNT}"
else
    echo ""
    echo -e "${RED}Build failed!${NC}"
    exit 1
fi
```

### 3. Link Check Script (scripts/check-links.sh)

Create a script to verify all links:

```bash
#!/bin/bash
#
# Oculus Operator Documentation - Link Checker
#
# Usage:
#   ./scripts/check-links.sh
#

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DOCS_DIR="$(dirname "$SCRIPT_DIR")"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}╔════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║   Oculus Operator Documentation Link Check ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════╝${NC}"
echo ""

cd "$DOCS_DIR"

# Activate venv if exists
if [[ -d ".venv" ]]; then
    source .venv/bin/activate
fi

# Check if linkchecker is installed
if ! command -v linkchecker &> /dev/null; then
    echo -e "${YELLOW}Installing linkchecker...${NC}"
    pip install linkchecker
fi

# Build docs first
echo -e "${BLUE}Building documentation...${NC}"
mkdocs build --site-dir /tmp/oculus-docs-check --quiet

# Start local server in background
echo -e "${BLUE}Starting temporary server...${NC}"
python3 -m http.server 8765 --directory /tmp/oculus-docs-check &
SERVER_PID=$!

# Wait for server to start
sleep 2

# Run link checker
echo -e "${BLUE}Checking links...${NC}"
echo ""

set +e
linkchecker http://localhost:8765 \
    --check-extern \
    --ignore-url='^https://github.com' \
    --ignore-url='^https://kubernetes.io' \
    --no-warnings

RESULT=$?
set -e

# Cleanup
kill $SERVER_PID 2>/dev/null || true
rm -rf /tmp/oculus-docs-check

echo ""
if [[ $RESULT -eq 0 ]]; then
    echo -e "${GREEN}✓ All links are valid!${NC}"
else
    echo -e "${RED}✗ Some links are broken. Please fix them.${NC}"
    exit 1
fi
```

### 4. Makefile (Makefile)

Create a Makefile for common operations:

```makefile
# Oculus Operator Documentation Makefile

.PHONY: help serve build clean check-links install

# Default target
help:
	@echo "Oculus Operator Documentation"
	@echo ""
	@echo "Available targets:"
	@echo "  make serve       - Start local development server"
	@echo "  make build       - Build static documentation"
	@echo "  make clean       - Remove build artifacts"
	@echo "  make check-links - Verify all links"
	@echo "  make install     - Install dependencies"

# Install dependencies
install:
	@python3 -m venv .venv
	@. .venv/bin/activate && pip install -r requirements-docs.txt
	@echo "Dependencies installed"

# Start development server
serve:
	@./scripts/serve-docs.sh

# Build static site
build:
	@./scripts/build-docs.sh

# Clean build artifacts
clean:
	@rm -rf site .venv __pycache__
	@echo "Cleaned build artifacts"

# Check links
check-links:
	@./scripts/check-links.sh
```

### 5. GitHub Actions Workflow (Optional)

Create `.github/workflows/docs.yml`:

```yaml
name: Documentation

on:
  push:
    branches: [main]
    paths:
      - 'operator/docs/**'
  pull_request:
    paths:
      - 'operator/docs/**'

jobs:
  build:
    runs-on: ubuntu-latest
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
          cache: 'pip'
          cache-dependency-path: 'operator/docs/requirements-docs.txt'
      
      - name: Install dependencies
        run: |
          cd operator/docs
          pip install -r requirements-docs.txt
      
      - name: Build documentation
        run: |
          cd operator/docs
          mkdocs build --strict
      
      - name: Upload artifact
        uses: actions/upload-artifact@v4
        with:
          name: documentation
          path: operator/docs/site

  # Optional: Deploy to GitHub Pages
  deploy:
    needs: build
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    
    permissions:
      pages: write
      id-token: write
    
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    
    steps:
      - name: Download artifact
        uses: actions/download-artifact@v4
        with:
          name: documentation
          path: ./site
      
      - name: Setup Pages
        uses: actions/configure-pages@v4
      
      - name: Upload to Pages
        uses: actions/upload-pages-artifact@v3
        with:
          path: ./site
      
      - name: Deploy to Pages
        id: deployment
        uses: actions/deploy-pages@v4
```

### 6. Update .gitignore

Add documentation build artifacts:

```gitignore
# Documentation
operator/docs/site/
operator/docs/.venv/
operator/docs/__pycache__/
```

## Implementation Steps

1. Finalize `scripts/serve-docs.sh`
2. Create `scripts/build-docs.sh`
3. Create `scripts/check-links.sh`
4. Make all scripts executable: `chmod +x scripts/*.sh`
5. Create `Makefile`
6. (Optional) Create GitHub Actions workflow
7. Update `.gitignore`

## Testing

After creating scripts:

```bash
cd operator/docs

# Test serve script
./scripts/serve-docs.sh

# Test build script
./scripts/build-docs.sh

# Test link checker
./scripts/check-links.sh

# Test Makefile
make help
make build
make clean
```

## Next Steps

After completing scripts:
1. Test all scripts work correctly
2. Proceed to `07_review_and_polish.md`

