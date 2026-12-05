# Pre-Deploy Validation Pattern

**Version:** 1.0  
**Date:** 2026-12-05  
**Project:** sc-oam-app  
**Status:** Complete  
**Applies to:** `web/src/components/Layout/pre-deploy-check.cjs`, `web/src/components/Layout/post-build-check.cjs`, `web/package.json`, `.git/hooks/pre-commit`, `.git/hooks/pre-push`

---

## 1. Overview

The Pre-Deploy Validation pattern catches frontend code errors **before they reach Docker containers**, preventing broken code from being deployed to QA/production environments. It runs at three gates:

1. **Pre-deploy** — Before the Vite build
2. **Post-build** — After the Vite build, verifying bundle contents
3. **Git hooks** — Pre-commit and pre-push hooks that run both checks

---

## 2. Pipeline Flow

```
Developer commits code
        │
        ▼
┌─────────────────┐
│  pre-commit hook │
│                 │
│  1. npm run build  │
│  2. pre-deploy check │
│  3. post-build check │
└─────────────────┘
        │
    Pass → Commit allowed
    Fail → Commit blocked
```

```
Developer pushes code
        │
        ▼
┌─────────────────┐
│  pre-push hook  │
│                 │
│  1. npm run build  │
│  2. pre-deploy check │
│  3. post-build check │
└─────────────────┘
        │
    Pass → Push allowed
    Fail → Push blocked
```

---

## 3. Pre-Deploy Check (`pre-deploy-check.cjs`)

Runs before `npm run build`. Checks:

| Check | Description | Blocks on failure? |
|-------|-------------|---------------------|
| TypeScript type checking | `npx tsc --noEmit` | Yes |
| Undefined variable references | Scans JSX dependency arrays | Yes |
| Component usage | All JSX components imported before use | Yes |
| Asset existence | All referenced images/assets exist in `web/public/` | Yes |
| Environment variables | All `import.meta.env.VITE_*` defined in `.env` | Yes |
| File size limit | Warns on files > 500 lines | Warning only |

---

## 4. Post-Build Check (`post-build-check.cjs`)

Runs after `npm run build`. Verifies the built bundle contains expected patterns and lacks deprecated ones:

| Pattern | Expected | Purpose |
|---------|----------|---------|
| `ThreeCanvas` | 0 references | Deprecated 3D canvas must be absent |
| `Pp` / `LogoCanvas` | ≥1 references | New branding code must be present |
| `video` | ≥1 references | Video animation must be present |
| `muted` | ≥1 references | Video autoplay requires muted attribute |
| `width="80%"` | ≥5 groups | All collapsible groups must have correct width |
| Old bundle hash (e.g. `BypztAUo`) | 0 references | Stale bundle must be absent |

---

## 5. Package.json Scripts

```json
{
  "scripts": {
    "build": "vite build",
    "postbuild": "node src/components/Layout/post-build-check.cjs",
    "predeploy": "node src/components/Layout/pre-deploy-check.cjs",
    "prebuild": "npm run predeploy"
  }
}
```

- `prebuild` runs `predeploy` automatically before every build
- `postbuild` runs automatically after every build
- Both can be run standalone for manual validation

---

## 6. Git Hooks

### Pre-Commit Hook (`.git/hooks/pre-commit`)

```bash
cd /Users/colin/Development/sc-oam-app/web || exit 1
echo "🔍 Pre-commit validation..."

# Step 1: Run the build
echo "🔨 Building..."
npm run build || { echo "❌ Build failed — commit blocked"; exit 1; }

# Step 2: Run pre-deploy check
echo "🔍 Running pre-deploy check..."
node src/components/Layout/pre-deploy-check.js || {
  echo "❌ Pre-deploy validation failed — commit blocked"
  exit 1
}

# Step 3: Run post-build verification
echo "🔍 Running post-build verification..."
node src/components/Layout/post-build-check.js || {
  echo "❌ Post-build verification failed — commit blocked"
  exit 1
}

echo "✅ Pre-commit checks passed"
```

### Pre-Push Hook (`.git/hooks/pre-push`)

Same as pre-commit, but runs before `git push`.

---

## 7. Installation

Git hooks are **not tracked by git**. Each developer installs them once per clone:

```bash
cd /Users/colin/Development/sc-oam-app/web
# Pre-commit hook
cat > .git/hooks/pre-commit << 'EOF'
#!/bin/sh
...
EOF
chmod +x .git/hooks/pre-commit

# Pre-push hook
cat > .git/hooks/pre-push << 'EOF'
#!/bin/sh
...
EOF
chmod +x .git/hooks/pre-push
```

---

## 8. Design Decisions

| Decision | Rationale |
|----------|-----------|
| Run build before checks | Catches build errors that static analysis misses |
| Post-build verifies bundle contents | Catches stale code served from browser cache |
| Git hooks block commit/push | Prevents broken code from entering the repo |
| Warnings don't block | File size > 500 lines warns but doesn't block (target, not ceiling) |
| Build runs in both hooks | Ensures deployed code always passes validation |

---

## 9. Failure Modes

| Scenario | Behavior |
|----------|----------|
| TypeScript errors | Commit/push blocked |
| Deprecated `ThreeCanvas` in bundle | Post-build check fails, commit/push blocked |
| Missing `muted` attribute on video | Post-build check fails (autoplay won't work) |
| Build fails | Commit/push blocked immediately |
| File > 500 lines | Warning only (does not block) |

---

## 10. Related Documentation

- `docs/architecture/frontend.md` — Frontend architecture overview
- `docs/frontend/reference-db-table-viewer-fix.md` — Table Viewer fix (validated by this pattern)
- `AGENTS.md` — File Size Limit (500 lines target)
