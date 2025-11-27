# Oculus Operator Documentation

This directory contains the complete documentation for the Oculus Operator using MkDocs with Material theme.

## Quick Start

### Prerequisites

- Python 3.13+
- [uv](https://docs.astral.sh/uv/getting-started/installation/) - Fast Python package installer

### Local Development

To run the documentation server locally:

```bash
# From the docs directory
./scripts/serve-docs.sh

# Or specify custom host/port
./scripts/serve-docs.sh 8080 0.0.0.0
```

The documentation will be available at http://127.0.0.1:8000 (or your custom address).

### Building the Documentation

To build the static site:

```bash
# From the operator directory
cd /path/to/operator
uv run mkdocs build --config-file docs/mkdocs.yml

# Output will be in docs/site/
```

## Structure

```
docs/
├── mkdocs.yml              # MkDocs configuration
├── docs/                   # English documentation
│   ├── index.md           # Home page
│   ├── assets/            # Images, CSS, etc.
│   ├── user-guide/        # User documentation
│   ├── developer-guide/   # Developer documentation
│   ├── api-reference/     # API reference
│   └── ru/                # Russian translations
├── overrides/             # Theme customization
└── scripts/               # Helper scripts
    └── serve-docs.sh      # Local dev server
```

## Features

- **Internationalization**: Full support for English and Russian
- **Material Theme**: Modern, responsive design
- **Dark Mode**: Automatic dark/light theme switching
- **Code Highlighting**: Syntax highlighting for all major languages
- **Mermaid Diagrams**: Support for flowcharts and diagrams
- **Search**: Full-text search in both languages

## Writing Documentation

### Adding New Pages

1. Create a markdown file in the appropriate directory:
   - `docs/user-guide/` for user documentation
   - `docs/developer-guide/` for developer documentation
   - `docs/api-reference/` for API documentation

2. Add the page to `mkdocs.yml` navigation:
   ```yaml
   nav:
     - User Guide:
       - New Page: user-guide/new-page.md
   ```

3. For Russian translations, create corresponding files in `docs/ru/`

### Markdown Extensions

The documentation supports:

- Admonitions (notes, warnings, tips)
- Code blocks with syntax highlighting
- Tables
- Mermaid diagrams
- Task lists
- Tabs
- And more!

See the [PyMdown Extensions](https://facelessuser.github.io/pymdown-extensions/) documentation for details.

## CI/CD

The documentation can be automatically built and deployed using:

```bash
# Build for production
uv run mkdocs build --config-file docs/mkdocs.yml --strict

# Deploy to GitHub Pages (if configured)
uv run mkdocs gh-deploy --config-file docs/mkdocs.yml
```

## Dependencies

Documentation dependencies are managed via `pyproject.toml` using uv dependency groups:

```bash
# Install documentation dependencies
cd /path/to/operator
uv sync --group docs

# Add new documentation dependency
uv add --group docs package-name

# Run mkdocs with documentation dependencies
uv run mkdocs serve --config-file docs/mkdocs.yml
```

Current dependencies (in `pyproject.toml`):
```toml
[dependency-groups]
docs = [
    "mkdocs>=1.6.1",
    "mkdocs-material>=9.7.0",
    "mkdocs-mermaid2-plugin>=1.2.3",
    "mkdocs-static-i18n>=1.3.0",
    "pymdown-extensions>=10.17.1",
]
```

