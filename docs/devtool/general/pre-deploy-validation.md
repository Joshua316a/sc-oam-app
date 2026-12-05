# Pre-Deploy Validation

**Version:** 1.0  
**Date:** 2026-11-20  
**Project:** sc-oam-app  
**Status:** Complete  

---

## Table of Contents

1. [Purpose](#purpose)
2. [Files Created](#files-created)
3. [What It Checks](#what-it-checks)
4. [How It Works](#how-it-works)
5. [How to Run Locally](#how-to-run-locally)
6. [Installing Git Hooks](#installing-git-hooks)
7. [Adding New Checks](#adding-new-checks)
8. [Example Output](#example-output)

---

## Purpose

Pre-deploy validation runs **before** any Docker image is built. It catches code errors at the source level so that broken code never reaches Docker containers. This prevents:

- Build failures inside Docker (slow feedback loop)
- Runtime errors in production (blank screens, missing imports)
- Wasted time rebuilding Docker images for code-level errors

## Files Created

| File | Purpose |
|------|---------|
| `web/src/components/Layout/pre-deploy-check.js` | Validation logic (imports, JSX components, image assets, env vars) |
| `web/package.json` | `predeploy` script that runs before `build` |
| `.git/hooks/pre-commit` | Runs pre-deploy check before every commit |
| `.git/hooks/pre-push` | Runs pre-deploy check before every push |
| `docs/devtool/pre-deploy-validation.md` | This documentation |

---

## What It Checks

| Check | Description |
|-------|-------------|
| **Import resolution** | All `import ... from '...'` statements resolve to existing files |
| **Component usage** | All JSX components used are imported before use |
| **Asset existence** | All referenced images/assets exist in `web/public/` |
| **Environment variables** | All `import.meta.env.VITE_*` variables defined in `.env` |

### Example Output — Success

```
✅ Pre-deploy validation passed — all imports resolve, no missing components
```

### Example Output — Failure

```
❌ PRE-DEPLOY VALIDATION FAILED:
  ❌ web/src/components/Layout/MainCanvas.tsx: Import "./LogoCanvas" → /Users/colin/Development/sc-oam-app/web/src/components/LogoCanvas does not exist
  ❌ web/src/components/Layout/MainCanvas.tsx: Component <ThreeCanvas> used but not imported
```

When this happens, `npm run build` exits with code 1 and **no Docker image is built**.

---

## How It Works

### 1. Pre-deploy script

`web/src/components/Layout/pre-deploy-check.js` runs as part of `npm run build` via the `prebuild` script. It:

1. Scans all `.tsx` and `.ts` files in `web/src/`
2. Validates all imports resolve to existing files
3. Verifies all JSX components are imported before use
4. Verifies all image/assets referenced exist in `web/public/`
5. Verifies all environment variables referenced exist in `.env`

### 2. Package.json integration

```json
{
  "scripts": {
    "predeploy": "node src/components/Layout/pre-deploy-check.js",
    "build": "vite build",
    "prebuild": "npm run predeploy"
  }
}
```

The `predeploy` script runs automatically before `npm run build`. If it fails, `npm run build` exits with code 1 and no Docker image is built.

### 3. Git Hooks (local only)

Git hooks are not tracked by git. Each developer installs them once per clone:

**Pre-commit hook** (`.git/hooks/pre-commit`):

```bash
#!/bin/sh
cd /Users/colin/Development/sc-oam-app/web || exit 1
echo "🔍 Pre-commit validation..."
npm run build || { echo "❌ Build failed — commit blocked"; exit 1; }
node src/components/Layout/pre-deploy-check.js || {
  echo "❌ Pre-deploy validation failed — commit blocked"
  exit 1
}
echo "✅ Pre-commit checks passed"
```

**Pre-push hook** (`.git/hooks/pre-push`):

```bash
#!/bin/sh
cd /Users/colin/Development/sc-oam-app/web || exit 1
echo "🔍 Pre-push validation..."
npm run build || { echo "❌ Build failed — push blocked"; exit 1; }
node src/components/Layout/pre-deploy-check.js || {
  echo "❌ Pre-deploy validation failed — push blocked"
  exit 1
}
echo "✅ Pre-push checks passed"
```

Install once per clone:

```bash
cd /Users/colin/Development/sc-oam-app/web
# Pre-commit
cat > .git/hooks/pre-commit << 'EOF'
#!/bin/sh
cd /Users/colin/Development/sc-oam-app/web || exit 1
echo "🔍 Pre-commit validation..."
npm run build || { echo "❌ Build failed — commit blocked"; exit 1; }
node src/components/Layout/pre-deploy-check.js || {
  echo "❌ Pre-deploy validation failed — commit blocked"
  exit 1
}
echo "✅ Pre-commit checks passed"
EOF
chmod +x .git/hooks/pre-commit

# Pre-push
cat > .git/hooks/pre-push << 'EOF'
#!/bin/sh
cd /Users/colin/Development/sc-oam-app/web || exit 1
echo "🔍 Pre-push validation..."
npm run build || { echo "❌ Build failed — push blocked"; exit 1; }
node src/components/Layout/pre-deploy-check.js || {
  echo "❌ Pre-deploy validation failed — push blocked"
  exit 1
}
echo "✅ Pre-push checks passed"
EOF
chmod +x .git/hooks/pre-push
```

---

## Example Scenario

**Before:** Developer changes `MainCanvas.tsx` and forgets to import `ThreeCanvas`:

```
❌ PRE-DEPLOY VALIDATION FAILED:
  ❌ web/src/components/Layout/MainCanvas.tsx: Component <ThreeCanvas> used but not imported
```

The build fails immediately. Developer fixes the import, commits again, and the build succeeds.

**After:** Developer fixes the import, commits again, and the build succeeds.

---

## Adding New Checks

The script is modular. To add a new check, add a function to `pre-deploy-check.js`:

```javascript
// Example: Check all API endpoints referenced exist in backend routes
const apiEndpointRegex = /\/api\/[a-zA-Z0-9/_-]+/g;
let apiMatch;
while ((match = apiEndpointRegex.exec(content)) !== null) {
  const endpoint = match[1];
  const knownEndpoints = [
    '/api/features',
    '/api/auth/status',
    '/api/auth/local_admin/login',
  ];
  if (!knownEndpoints.includes(endpoint)) {
    errors.push(`❌ ${filePath}: API endpoint "${endpoint}" not found in backend routes`);
  }
}
```

Add the call to `checkFile()`:

```javascript
// After existing checks
apiEndpointCheck(filePath, content);
```

---

## Summary

| Component | Location | Purpose |
|-----------|----------|---------|
| Pre-deploy script | `web/src/components/Layout/pre-deploy-check.js` | Validation logic |
| Build script | `web/package.json` | `predeploy` script runs before `build` |
| Pre-commit hook | `.git/hooks/pre-commit` | Runs pre-deploy check before every commit |
| Pre-push hook | `.git/hooks/pre-push` | Runs pre-deploy check before every push |
| Documentation | `docs/devtool/pre-deploy-validation.md` | This document |

All checks run **before** any Docker image is built, ensuring broken code never reaches Docker containers.