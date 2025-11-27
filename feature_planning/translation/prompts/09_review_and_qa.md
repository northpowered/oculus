# Stage 9: Translation Review and Quality Assurance

## Objective

Perform comprehensive review of all translated documentation to ensure quality, consistency, and accuracy.

## Prerequisites

- All stages 1-8 completed
- All Russian documentation files created

## Review Checklist

### 1. Build Verification

```bash
cd operator/docs
mkdocs build --strict 2>&1 | tee build.log

# Check for errors
grep -i "error" build.log
grep -i "warning" build.log
```

**Expected:** No errors or warnings

---

### 2. Navigation Review

- [ ] All pages accessible from navigation
- [ ] Language switcher works correctly
- [ ] Breadcrumbs display correctly
- [ ] Table of contents works on each page

---

### 3. Terminology Consistency

Review each page against `TERMINOLOGY.md`:

| Term | Expected Russian | Check |
|------|------------------|-------|
| Installation | Установка | [ ] |
| Configuration | Конфигурация | [ ] |
| Component | Компонент | [ ] |
| Multitenancy | Мультитенантность | [ ] |
| Storage | Хранилище | [ ] |
| Troubleshooting | Устранение неполадок | [ ] |

Run consistency check:
```bash
# Check for inconsistent translations
grep -r "Конфигурирование" docs/ru/  # Should be "Конфигурация"
grep -r "Инсталляция" docs/ru/       # Should be "Установка"
```

---

### 4. Admonition Titles

All admonitions must have Russian titles:

```bash
# Find admonitions without Russian titles
grep -r '!!! note$' docs/ru/
grep -r '!!! warning$' docs/ru/
grep -r '!!! tip$' docs/ru/
```

**Expected:** No results (all should have titles like `!!! note "Примечание"`)

---

### 5. Code Examples

Verify code examples are unchanged:

- [ ] All YAML examples render correctly
- [ ] All Python examples have syntax highlighting
- [ ] All bash commands unchanged
- [ ] No Russian text inside code blocks

```bash
# Check for Cyrillic in code blocks (should be minimal)
grep -E '```(yaml|python|bash)' -A 20 docs/ru/**/*.md | grep -P '[а-яА-Я]'
```

---

### 6. Link Verification

```bash
# Check for broken internal links
cd operator/docs
./scripts/check-links.sh
```

Common issues to check:
- [ ] Links use correct relative paths
- [ ] No hardcoded `/en/` or `/ru/` in links
- [ ] External links work

---

### 7. Visual Review

Run local server and check each page:

```bash
mkdocs serve
```

For each Russian page verify:

- [ ] No layout issues
- [ ] Tables display correctly
- [ ] Diagrams render
- [ ] Images load
- [ ] Dark/light theme works
- [ ] Mobile view is usable

---

### 8. Search Functionality

Test Russian search:

1. Open documentation
2. Switch to Russian
3. Search for:
   - "установка" → should find installation page
   - "конфигурация" → should find configuration page
   - "мультитенантность" → should find multitenancy page

---

### 9. Content Accuracy

For each section, verify technical accuracy:

#### User Guide
- [ ] Installation steps are correct
- [ ] Configuration options match actual CRD
- [ ] Component descriptions are accurate
- [ ] Troubleshooting steps are valid

#### Developer Guide
- [ ] Architecture diagrams are accurate
- [ ] Code examples work
- [ ] API descriptions match code
- [ ] Testing instructions work

#### API Reference
- [ ] All fields documented
- [ ] Default values are correct
- [ ] Types are accurate
- [ ] Examples are valid

---

### 10. Language Quality

Review for natural Russian:

- [ ] No machine translation artifacts
- [ ] Sentences flow naturally
- [ ] Technical explanations are clear
- [ ] Consistent formal "вы" form used

---

## Common Issues and Fixes

### Issue: Broken internal link
```markdown
# Wrong
[Установка](installation.md)  # Missing path

# Correct
[Установка](user-guide/installation.md)
```

### Issue: Missing admonition title
```markdown
# Wrong
!!! warning
    Content

# Correct
!!! warning "Предупреждение"
    Content
```

### Issue: Translated code
```yaml
# Wrong
apiVersion: oculus.io/v1
включен: true  # Should be "enabled"

# Correct
apiVersion: oculus.io/v1
enabled: true
```

### Issue: Inconsistent terminology
Use search and replace to fix:
```bash
# Example: fix inconsistent translation
sed -i 's/Инсталляция/Установка/g' docs/ru/**/*.md
```

---

## Final Sign-off

When all checks pass, update `CHECKLIST.md`:

```markdown
## Translation Complete

- **Date:** YYYY-MM-DD
- **Reviewed by:** [Name]
- **Build status:** Passing
- **Pages translated:** XX
- **Quality score:** X/10

### Verification
- [x] Build passes with --strict
- [x] All navigation works
- [x] Search works in Russian
- [x] No broken links
- [x] Terminology consistent
- [x] Visual review complete
```

---

## Post-Translation Tasks

1. **Update documentation README** with Russian version info
2. **Notify team** about Russian documentation availability
3. **Set up feedback mechanism** for translation improvements
4. **Schedule periodic review** (quarterly)

---

## Maintenance

### Keeping translations in sync

When English documentation is updated:

1. Identify changed files
2. Update corresponding Russian files
3. Run review checklist for changed pages
4. Update terminology if needed

### Adding new content

1. Create English version first
2. Create Russian version following same structure
3. Add to navigation
4. Run build verification


