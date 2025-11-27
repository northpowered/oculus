# Agent Prompt: Review and Polish Documentation

## Objective

Perform final review, quality assurance, and polishing of all documentation to ensure it is complete, accurate, and user-friendly.

## Context

You are performing the final review of the Oculus Operator documentation before it is considered complete. This involves checking for accuracy, completeness, consistency, and overall quality.

## Current State

- All documentation sections have been created
- Both English and Russian versions exist
- Scripts and tooling are in place

## Task

Review all documentation and fix any issues found.

## Review Checklist

### 1. Content Accuracy

For each documentation page, verify:

- [ ] Technical information is accurate and up-to-date
- [ ] All code examples work correctly
- [ ] Configuration options match the actual CRD schema
- [ ] Default values are correct
- [ ] Field names match the Pydantic models

#### Verification Steps

```bash
# Check that YAML examples are valid
cd operator/docs/docs

# Find all YAML code blocks and validate
grep -r "```yaml" . --include="*.md" -A 20 | \
  while read line; do
    # Extract and validate YAML
    echo "$line" | yq .
  done
```

### 2. Link Verification

Check all links work:

```bash
cd operator/docs
./scripts/check-links.sh
```

Fix any broken links:
- Internal links between pages
- Links to external documentation
- Anchor links within pages

### 3. Navigation Review

Verify navigation structure:

- [ ] All pages are reachable from navigation
- [ ] Navigation labels are clear
- [ ] Hierarchies are logical
- [ ] "Next" links at page bottoms are correct

### 4. Language Consistency

#### English Documentation

- [ ] Consistent use of terminology
- [ ] No typos or grammatical errors
- [ ] Clear and concise writing
- [ ] Proper use of technical terms

#### Russian Documentation

- [ ] Translations are accurate
- [ ] Natural Russian language flow
- [ ] Technical terms handled consistently
- [ ] No machine translation artifacts

### 5. Visual Review

Run documentation locally and visually check:

```bash
cd operator/docs
./scripts/serve-docs.sh
```

Check:
- [ ] All pages render correctly
- [ ] Code blocks have proper syntax highlighting
- [ ] Diagrams render correctly
- [ ] Tables are formatted properly
- [ ] Admonitions display correctly
- [ ] Dark/light theme works
- [ ] Mobile view is usable

### 6. Search Functionality

Test search in both languages:

- [ ] English search finds relevant pages
- [ ] Russian search finds relevant pages
- [ ] Search highlights work
- [ ] Search suggestions appear

### 7. Code Examples Review

For each code example, verify:

#### YAML Examples
```yaml
# Every YAML example should be:
# 1. Syntactically correct
# 2. Properly indented (2 spaces)
# 3. Include comments for complex parts
# 4. Reflect actual CRD structure
```

#### Python Examples
```python
# Every Python example should be:
# 1. Syntactically correct
# 2. Include necessary imports
# 3. Use type hints where appropriate
# 4. Follow project code style
```

#### Bash Examples
```bash
# Every bash example should be:
# 1. Use proper quoting
# 2. Include error handling where appropriate
# 3. Use commonly available commands
```

### 8. Image and Asset Review

- [ ] All images load correctly
- [ ] Images are appropriately sized
- [ ] Alt text is provided
- [ ] Diagrams are clear and readable

### 9. SEO and Metadata

Check each page has:
- [ ] Descriptive title
- [ ] Clear first paragraph (used for search snippets)
- [ ] Appropriate headings hierarchy

### 10. Build Verification

Run full build and check for warnings:

```bash
cd operator/docs
mkdocs build --strict 2>&1 | tee build.log

# Check for any warnings
grep -i "warning" build.log
grep -i "error" build.log
```

## Common Issues to Fix

### Broken Internal Links

```markdown
# Wrong
[Installation](installation.md)  # Missing path

# Correct
[Installation](user-guide/installation.md)  # Full relative path
```

### Inconsistent Terminology

```markdown
# Choose one and use consistently:
- "OculusPlatform" (CRD name)
- "platform" (general reference)
- Not: "Oculus platform", "oculus-platform", "Platform"
```

### Missing Admonition Titles in Russian

```markdown
# Wrong
!!! warning
    Content

# Correct
!!! warning "Предупреждение"
    Content
```

### Code Block Language Tags

```markdown
# Wrong
```
apiVersion: oculus.io/v1
```

# Correct
```yaml
apiVersion: oculus.io/v1
```
```

## Polish Tasks

### 1. Add Missing Elements

- Add "Edit on GitHub" links
- Add "Last updated" timestamps
- Add version information
- Add contributor acknowledgments

### 2. Improve User Experience

- Add more cross-references between related pages
- Add "See also" sections
- Improve code example annotations
- Add more visual diagrams

### 3. Accessibility Improvements

- Ensure sufficient color contrast
- Add alt text to all images
- Verify keyboard navigation works
- Test with screen reader (optional)

## Final Quality Gates

Before marking documentation complete:

1. **Build passes**: `mkdocs build --strict` succeeds
2. **No broken links**: Link checker passes
3. **Both languages work**: EN and RU versions functional
4. **Scripts work**: All documentation scripts function
5. **Examples validate**: All code examples are correct
6. **Review complete**: All checklist items addressed

## Sign-off Template

When documentation is complete, update CHECKLIST.md with:

```markdown
## Documentation Complete

- Date: YYYY-MM-DD
- Reviewed by: [Name]
- Build verified: Yes/No
- Languages: EN ✓, RU ✓
- Total pages: XX
- Total words: ~XX,XXX

### Known Issues
- None / List any
```

## Post-Completion Tasks

After documentation is approved:

1. Merge to main branch
2. Tag documentation version
3. Deploy to documentation hosting (if applicable)
4. Announce documentation availability
5. Set up feedback collection

## Maintenance Plan

Establish ongoing documentation maintenance:

1. Update with each feature release
2. Review quarterly for accuracy
3. Monitor for broken external links
4. Collect and address user feedback
5. Keep dependencies updated

