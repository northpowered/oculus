#!/bin/bash

# Oculus Operator Documentation - Local Development Server
# This script sets up and runs the documentation locally

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DOCS_DIR="$(dirname "$SCRIPT_DIR")"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}╔════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║   Oculus Operator Documentation Server     ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════╝${NC}"
echo ""

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is required but not installed.${NC}"
    exit 1
fi

# Navigate to docs directory
cd "$DOCS_DIR"

# Check if uv is available
if ! command -v uv &> /dev/null; then
    echo -e "${RED}Error: uv is required but not installed.${NC}"
    echo -e "${YELLOW}Install from: https://docs.astral.sh/uv/getting-started/installation/${NC}"
    exit 1
fi

# Parse command line arguments
PORT=${1:-8000}
HOST=${2:-127.0.0.1}

echo -e "${GREEN}Starting documentation server...${NC}"
echo -e "${GREEN}URL: http://${HOST}:${PORT}${NC}"
echo -e "${YELLOW}Press Ctrl+C to stop${NC}"
echo ""

# Navigate to parent directory (operator/) where pyproject.toml is located
cd "$(dirname "$DOCS_DIR")"

# Start MkDocs development server using uv with docs dependency group
uv run --group docs mkdocs serve --config-file docs/mkdocs.yml --dev-addr "${HOST}:${PORT}"

