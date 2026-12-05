# Development Tools Documentation

This directory contains documentation for development tools, infrastructure, and tooling used across the sc-oam-app project.

## Structure

Each development tool has its own directory:

| Directory | Description |
|-----------|-------------|
| [general/](general/) | Cross-environment documentation that applies to multiple tools |
| [git/](git/) | Git and version control tooling |
| [python/](python/) | Python-specific development tooling |
| [lint/](lint/) | Linting and code quality tools |
| [docker/](docker/) | Docker and containerization tooling |

## How to Use

Each subdirectory contains documentation specific to that tool. When documentation applies to multiple environments, it is placed in the `general/` directory instead.

## Adding New Documentation

1. Create a new directory under `docs/devtool/` for the tool (e.g., `docker/`, `git/`, `python/`, `lint/`)
2. Place documentation files inside that directory
3. Add an entry to this index file
4. If documentation applies to multiple environments, place it in `general/` instead

---

## Current Documentation

| File | Location | Description |
|------|----------|-------------|
| Pre-deploy Validation | `general/pre-deploy-validation.md` | Pre-deploy validation checks that run before Docker build to catch code errors before they reach containers |
