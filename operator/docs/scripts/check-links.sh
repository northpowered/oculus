#!/bin/bash
#
# Oculus Operator Documentation - Link Checker
#
# Usage:
#   ./scripts/check-links.sh
#
# This script builds the documentation and checks for broken links.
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
echo -e "${BLUE}║   Oculus Documentation Link Checker        ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════╝${NC}"
echo ""

# Check uv
if ! command -v uv &> /dev/null; then
    echo -e "${RED}Error: uv is required but not installed.${NC}"
    echo -e "${YELLOW}Install from: https://docs.astral.sh/uv/getting-started/installation/${NC}"
    exit 1
fi

# Navigate to operator directory
cd "$OPERATOR_DIR"

# Build directory
BUILD_DIR="/tmp/oculus-docs-check-$$"

# Build docs
echo -e "${BLUE}Building documentation...${NC}"
if ! uv run --group docs mkdocs build --config-file docs/mkdocs.yml --site-dir "$BUILD_DIR" --quiet; then
    echo -e "${RED}✗ Build failed!${NC}"
    exit 1
fi
echo -e "${GREEN}✓${NC} Documentation built"

# Start local server in background
echo -e "${BLUE}Starting temporary server on port 8765...${NC}"
python3 -m http.server 8765 --directory "$BUILD_DIR" &>/dev/null &
SERVER_PID=$!

# Ensure cleanup on exit
cleanup() {
    echo ""
    echo -e "${BLUE}Cleaning up...${NC}"
    kill $SERVER_PID 2>/dev/null || true
    rm -rf "$BUILD_DIR"
}
trap cleanup EXIT

# Wait for server to start
sleep 2
echo -e "${GREEN}✓${NC} Server started (PID: $SERVER_PID)"

# Check for link checker tools
echo ""
echo -e "${BLUE}Checking links...${NC}"
echo ""

# Simple link checker using grep and curl
BROKEN_LINKS=0

# Find all internal links
echo -e "${YELLOW}Checking internal links...${NC}"
find "$BUILD_DIR" -name "*.html" -type f | while read -r file; do
    # Extract href attributes
    grep -oP 'href="\K[^"]+' "$file" 2>/dev/null | while read -r link; do
        # Skip external links, anchors, and mailto
        if [[ "$link" =~ ^http ]] || [[ "$link" =~ ^# ]] || [[ "$link" =~ ^mailto ]]; then
            continue
        fi
        
        # Resolve relative path
        dir=$(dirname "$file")
        target="$dir/$link"
        
        # Check if file exists
        if [[ ! -e "$target" ]]; then
            echo -e "${RED}✗ Broken link: $link (in $(basename $file))${NC}"
            ((BROKEN_LINKS++))
        fi
    done
done

# Check external links (sample check)
echo ""
echo -e "${YELLOW}Checking external links (sample)...${NC}"
echo -e "${BLUE}Tip: For comprehensive external link checking, install 'linkchecker'${NC}"

# Test a few critical URLs
URLS_TO_CHECK=(
    "http://localhost:8765"
    "http://localhost:8765/index.html"
    "http://localhost:8765/ru/index.html"
)

for url in "${URLS_TO_CHECK[@]}"; do
    if curl -s -o /dev/null -w "%{http_code}" "$url" | grep -q "200"; then
        echo -e "${GREEN}✓${NC} $url"
    else
        echo -e "${RED}✗${NC} $url"
        ((BROKEN_LINKS++))
    fi
done

# Result
echo ""
if [[ $BROKEN_LINKS -eq 0 ]]; then
    echo -e "${GREEN}╔════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║  ✓ All checked links are valid!           ║${NC}"
    echo -e "${GREEN}╚════════════════════════════════════════════╝${NC}"
    exit 0
else
    echo -e "${RED}╔════════════════════════════════════════════╗${NC}"
    echo -e "${RED}║  ✗ Found $BROKEN_LINKS broken link(s)              ║${NC}"
    echo -e "${RED}╚════════════════════════════════════════════╝${NC}"
    exit 1
fi

