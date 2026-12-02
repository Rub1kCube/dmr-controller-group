# Contributing

## Environment setup

1. Install uv, just, Git, and Bash.
2. Clone the repository and change into its directory. For a newly generated
   project, run `git init`.
3. Run `just install` to install the project, all dependency groups and extras,
   and Git hooks through prek. Development uses Python 3.14;
   uv manages its version through `.python-version`.

Run `just install` again after changing dependencies. Commands set
`UV_NO_SYNC=1`, so the environment is not synchronized automatically.

`just --list` shows the available development commands, defined in `justfile`.
Git hook checks are configured in `.pre-commit-config.yml` and run through prek.

## Making changes

1. Create a separate branch from `main` and make your changes.
2. Run `just check` and review automatic fixes, including changes to `uv.lock`.
3. Run `just check-all` before opening a pull request.

Commit messages and pull request titles must follow
[Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/), for example,
`fix: handle invalid API responses`. The pre-commit hook checks staged changes,
applies fixes, and stops if files change. Review the result and stage the updated files again.

### Checks

```bash
just check                    # Run all hooks on tracked files and apply fixes
just check mypy               # Run one configured hook
just check pyright
just check deptry
just format                   # Apply Ruff fixes and formatting
just lint                     # Check code and formatting without fixes
just type-check               # Run mypy and Pyright
just check-all                # Check the environment, tests, docs, and all prek hooks
```

Hooks check code with Ruff, types, documentation markup, spelling,
TOML/YAML syntax, dependency declarations, and lock file consistency.

Deptry analyzes the library using metadata from the installed environment.
Declare every directly imported runtime dependency, including dependencies from extras.

`just check-all` checks the lock file and installed environment, runs tests,
builds documentation with warnings treated as errors, runs doctests,
and then runs all prek hooks with automatic fixes.
`just build` builds a wheel in `dist/`.

### Tests and coverage

```bash
just test
just test tests/integration/test_routing.py
just test -k 'example or smoke'
just test --cov=dmr_controller_group --cov-report=term-missing --cov-report=xml
```

Tests run in three processes. Coverage collection is enabled separately:
the last command measures library coverage, reports uncovered lines,
and creates `coverage.xml`. Git ignores `.coverage`, `coverage.xml`, and other reports.

Tests for declarations, controller compilation, and OpenAPI are in `tests/unit/`;
HTTP request tests are in `tests/integration/`. Shared models and base classes
live in `tests/fixtures/`, and fixture factory types live in `tests/types.py`.
The `mount_group` fixture is available only to integration tests.

### Development commands

```bash
just doctor                   # Check local development tools
just package                  # Check the lock file and installed dependencies
just build                    # Build a wheel
just docs                     # Clean and build HTML documentation
just docs html doctest        # Build specific Sphinx targets
just docs-check               # Run a strict build, doctests, and LLM artifact checks
just docs-linkcheck           # Check external links
just docs-serve               # Serve documentation on localhost:8000
```

## Updating dependencies and cleaning up

Edit Python dependencies in `pyproject.toml`, run `just install`,
and commit the updated `uv.lock`. `just lock` updates only the lock file.
`just upgrade` updates Python dependencies, synchronizes all groups and extras,
and updates hook versions in `.pre-commit-config.yml`.
Review the changes and run the checks again.

`just clean` removes build artifacts and caches. `just venv-remove`
(alias `destroy`) removes `.venv`; `just reinstall` removes the environment
and artifacts, then installs everything again. Use `just install` for routine synchronization.

## Documentation

Update documentation and docstrings when public behavior changes.
Follow the [documentation guidelines](docs/pages/documentation-guidelines.rst)
and run `just docs-check`. Run `just docs-linkcheck` after changing external links.
