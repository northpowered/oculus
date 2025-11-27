# Oculus Documentation - Quick Reference

## 📚 Common Commands

### Local Development

```bash
cd operator/docs

# Start development server (http://localhost:8000)
make serve

# Custom port
./scripts/serve-docs.sh 8080
```

### Building

```bash
cd operator/docs

# Build documentation
make build

# Clean build artifacts
make clean
```

### Testing

```bash
cd operator/docs

# Check links
make check-links

# Run all tests (build + links)
make test
```

### Deployment

```bash
cd operator/docs

# Deploy to GitHub Pages
make deploy
```

---

## 📁 Documentation Structure

```
operator/docs/
├── docs/                    # Source files
│   ├── index.md            # Home page (English)
│   ├── user-guide/         # User documentation
│   ├── developer-guide/    # Developer documentation
│   ├── api-reference/      # API reference
│   └── ru/                 # Russian translations
├── scripts/
│   ├── serve-docs.sh       # Development server
│   ├── build-docs.sh       # Build documentation
│   └── check-links.sh      # Link checker
├── mkdocs.yml              # MkDocs configuration
├── Makefile                # Common tasks
└── site/                   # Built documentation (generated)
```

---

## 🚀 Quick Start for Contributors

### 1. Edit Documentation

```bash
# Edit English docs
vim operator/docs/docs/user-guide/quickstart.md

# Edit Russian docs
vim operator/docs/docs/ru/user-guide/quickstart.md
```

### 2. Preview Changes

```bash
cd operator/docs
make serve
# Open http://localhost:8000
```

### 3. Build and Test

```bash
cd operator/docs
make build
make check-links  # Optional
```

### 4. Commit and Push

```bash
git add operator/docs/
git commit -m "docs: Update quickstart guide"
git push
```

GitHub Actions will automatically:
- ✅ Build documentation
- ✅ Check for errors
- ✅ Deploy to GitHub Pages (on main branch)

---

## 🛠️ Makefile Targets

| Command | Description |
|---------|-------------|
| `make help` | Show available commands |
| `make serve` | Start development server |
| `make build` | Build static documentation |
| `make clean` | Remove build artifacts |
| `make check-links` | Verify links |
| `make deploy` | Deploy to GitHub Pages |
| `make test` | Run all tests |

---

## 📝 File Locations

| What | Where |
|------|-------|
| English docs | `operator/docs/docs/` |
| Russian docs | `operator/docs/docs/ru/` |
| Configuration | `operator/docs/mkdocs.yml` |
| Scripts | `operator/docs/scripts/` |
| Build output | `operator/docs/site/` |
| GitHub Actions | `.github/workflows/docs.yml` |

---

## 🔧 Troubleshooting

### Build fails?
```bash
cd operator/docs
make clean
make build
```

### Server won't start?
```bash
# Check uv is installed
uv --version

# If not, install it
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Links broken?
```bash
cd operator/docs
make check-links
```

---

## 📖 Full Documentation

See complete guides:
- `SCRIPTS_AND_CI_COMPLETE.md` - Scripts and CI reference
- `DOCUMENTATION_COMPLETE.md` - Overall documentation status
- `RUSSIAN_TRANSLATION_PLAN.md` - Translation guidelines

---

## 🎯 For New Contributors

1. Read `operator/docs/README.md`
2. Run `make serve` to preview docs
3. Edit files in `operator/docs/docs/`
4. Test with `make build`
5. Submit PR

GitHub Actions handles the rest! 🚀

