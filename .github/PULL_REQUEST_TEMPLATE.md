## Description

<!--- Describe your changes in detail -->

## Type of Change

<!--- Put an `x` in all boxes that apply: -->

- [ ] Bug fix (non-breaking change which fixes an issue)
- [ ] New feature (non-breaking change which adds functionality)
- [ ] Breaking change (fix or feature that would cause existing functionality to not work as expected)
- [ ] Documentation update
- [ ] Refactoring (no functional changes)
- [ ] Test coverage
- [ ] Security fix

## Related Issues

<!--- Link any related issues or PRs: -->

- Fixes #

## Testing

<!--- Describe how you tested your changes: -->

- [ ] Local QA environment (`./run.sh qa core --base-port 8000 --frontend-port 3000`)
- [ ] Backend health check (`http://localhost:8000/health`)
- [ ] Frontend loads (`http://localhost:3000/`)
- [ ] Extraction pipeline end-to-end
- [ ] `pytest -v tests/api/` passes
- [ ] `npm run build` + post-build verification passes

## Breaking Changes

<!--- Describe any breaking changes, schema migrations, or API changes: -->

- [ ] No breaking changes
- [ ] Database migration required (run `alembic upgrade head`)
- [ ] Frontend API contract changed
- [ ] Environment variable changes

## Files Modified

<!--- List key files changed: -->

- 

## Screenshots / Evidence

<!--- If applicable, add screenshots or logs showing the change works: -->

## Checklist

<!--- Put an `x` in all boxes that apply: -->

- [ ] I have read the AGENTS.md guidelines
- [ ] No source file exceeds 500 lines (or documented exception)
- [ ] No hardcoded OAuth credentials or secrets committed
- [ ] Alembic migrations created for any schema changes
- [ ] Tests added/updated for new functionality
- [ ] Documentation updated (docs/, README, AGENTS.md as needed)
- [ ] QA environment verified working
