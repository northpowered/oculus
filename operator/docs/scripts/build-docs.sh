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
OPERATOR_DIR="$(dirname "$DOCS_DIR")"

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

PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
echo -e "${GREEN}✓${NC} Python ${PYTHON_VERSION} found"

# Check uv
if ! command -v uv &> /dev/null; then
    echo -e "${RED}Error: uv is required but not installed.${NC}"
    echo -e "${YELLOW}Install from: https://docs.astral.sh/uv/getting-started/installation/${NC}"
    exit 1
fi

echo -e "${GREEN}✓${NC} uv found"

# Parse arguments
OUTPUT_DIR=${1:-site}

# Navigate to operator directory (where pyproject.toml is)
cd "$OPERATOR_DIR"

echo -e "${BLUE}Building documentation...${NC}"
echo ""

# Clean previous build
# Site directory is relative to docs directory, but not inside docs/docs
SITE_PATH="$DOCS_DIR/$OUTPUT_DIR"
if [[ -d "$SITE_PATH" ]]; then
    rm -rf "$SITE_PATH"
    echo -e "${GREEN}✓${NC} Cleaned previous build"
fi

# Build
echo -e "${BLUE}Running mkdocs build...${NC}"
# Use absolute path for site-dir to avoid issues
# Note: Not using --strict mode as some files may not exist yet (developer guide extensions)
if uv run --group docs mkdocs build --config-file docs/mkdocs.yml --site-dir "$SITE_PATH"; then
    echo ""
    echo -e "${GREEN}╔════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║  Build successful!                         ║${NC}"
    echo -e "${GREEN}╚════════════════════════════════════════════╝${NC}"
    
    # Show statistics
    echo ""
    echo -e "${BLUE}Build Statistics:${NC}"
    
    # Size
    SIZE=$(du -sh "$SITE_PATH" 2>/dev/null | cut -f1 || echo "Unknown")
    echo -e "  Total size: ${SIZE}"
    
    # Count files
    FILE_COUNT=$(find "$SITE_PATH" -type f 2>/dev/null | wc -l | tr -d ' ' || echo "Unknown")
    echo -e "  Total files: ${FILE_COUNT}"
    
    # Count HTML files
    HTML_COUNT=$(find "$SITE_PATH" -type f -name "*.html" 2>/dev/null | wc -l | tr -d ' ' || echo "Unknown")
    echo -e "  HTML pages: ${HTML_COUNT}"
    
    echo ""
    echo -e "${GREEN}Output directory: ${SITE_PATH}${NC}"
    echo ""
    echo -e "${YELLOW}Tip: Serve locally with 'python3 -m http.server --directory $SITE_PATH'${NC}"
else
    echo ""
    echo -e "${RED}╔════════════════════════════════════════════╗${NC}"
    echo -e "${RED}║  Build failed!                             ║${NC}"
    echo -e "${RED}╚════════════════════════════════════════════╝${NC}"
    exit 1
fi

