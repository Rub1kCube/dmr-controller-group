set positional-arguments
set shell := ["bash", "-euo", "pipefail", "-c"]
set dotenv-load := false

# Cookiecutter sets the Python version when generating the project.
export DEV_PYTHON := "3.14"

# Update the environment explicitly with install, upgrade, and reinstall.
export UV_NO_SYNC := "1"
export UV_LINK_MODE := "copy"

export JUST_BIN := just_executable()
export JUST_FILE := justfile()

alias destroy := venv-remove
alias mypy := type-mypy
alias pyright := type-pyright

# Documentation module
mod _docs 'docs/justfile'

# List available commands
_default:
    @"$JUST_BIN" --justfile "$JUST_FILE" --list --unsorted --list-submodules

_check-git:
    @command -v git >/dev/null 2>&1 || { printf 'git was not found in PATH\n' >&2; exit 1; }

_check-uv:
    @command -v uv >/dev/null 2>&1 || { printf 'uv was not found in PATH\n' >&2; exit 1; }

_check-all: _check-git _check-uv

# Check local development tools
[group('dev')]
doctor: _check-all
    git --version
    uv --version
    "$JUST_BIN" --version

# Install the project, all dependency groups, and Git hooks
[group('dev')]
install: _check-all
    uv python pin "$DEV_PYTHON"
    uv sync --all-groups --all-extras
    uv run prek install --install-hooks

# Remove the environment and artifacts, then reinstall the project
[group('dev')]
reinstall: _check-all venv-remove clean install

# Update dependencies
[group('dev')]
upgrade: _check-all
    uv lock --upgrade
    uv sync --all-groups --all-extras
    uv run prek autoupdate

# Synchronize uv.lock with current dependencies
[group('dev')]
lock: _check-uv
    uv lock

# Format code and apply Ruff fixes
[group('dev')]
format *paths: _check-uv
    uv run python -m ruff check --fix "$@"
    uv run python -m ruff format "$@"

# Run prek hooks on tracked files and apply fixes
[group('dev')]
check *args: _check-uv
    uv run prek run --all-files "$@"

# Build a wheel
[group('dev')]
build: _check-uv
    uv build --wheel

# Remove the virtual environment
[group('cleanup')]
venv-remove:
    rm -rf -- .venv

# Remove build, test, lint, and coverage artifacts
[group('cleanup')]
clean:
    rm -rf -- \
        .pytest_cache .ruff_cache .mypy_cache .hypothesis .precomcache \
        build dist wheelhouse .eggs .egg \
        docs/_build htmlcov .coverage coverage.xml coverage.json

# Run mypy
[group('typing')]
type-mypy *args: _check-uv
    uv run python -m mypy -n 4 "$@"

# Run Pyright
[group('typing')]
type-pyright *args: _check-uv
    uv run python -m pyright "$@"

# Run all type checks
[group('typing')]
type-check: type-mypy type-pyright

# Run tests
[group('testing')]
test *args: _check-uv
    uv run python -m pytest -n 3 -q "$@"

# Run local gRPC load tests
[group('testing')]
bench *args: _check-uv
    uv run python -m benchmarks.run "$@"

# Check code and formatting; check the entire project when no paths are given
[group('checks')]
lint *paths: _check-uv
    uv run python -m ruff check --no-fix "$@"
    uv run python -m ruff format --check --diff "$@"

# Check the lock file, installed environment, and dependency compatibility
[group('checks')]
package: _check-uv
    uv lock --check
    uv sync --all-groups --all-extras --locked --check
    uv pip check
    uv audit --preview-features audit-command

# Check dependencies, tests, documentation, and all prek hooks with fixes
[group('checks')]
check-all: package test docs-check
    uv run prek run --all-files

# Build HTML documentation
[group('docs')]
docs +targets='clean html': (_docs::build targets)

# Build HTML documentation and start a local server
[group('docs')]
docs-serve port='8000': docs
    uv run python -m http.server "{{ port }}" --bind 127.0.0.1 --directory docs/_build/html

# Build documentation with warnings treated as errors and run doctests
[group('docs')]
docs-check: _docs::check

# Check external documentation links
[group('docs')]
docs-linkcheck: _docs::linkcheck
