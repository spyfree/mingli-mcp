# Repository Guidelines

## Project Structure & Module Organization
- `mingli_mcp/cli.py`: CLI/entrypoint (exposes `mingli-mcp`).
- `mingli_mcp/core/`: Base abstractions (systems, models, results).
- `mingli_mcp/systems/`: Pluggable fortune systems (`ziwei/`, `bazi/`, `astrology/`).
- `mingli_mcp/transports/`: IO layers (`stdio`, `http`).
- `mingli_mcp/utils/`: Validation and formatting helpers.
- `tests/`: Pytest suites for systems and transports.
- `docs/`, `examples/`, `scripts/`: Guides, config samples, utilities.

## Build, Test, and Development Commands
```bash
# Setup (recommended)
python3 -m venv venv && source venv/bin/activate
pip install -e '.[dev]'  # or: pip install -r requirements.txt

# Run locally
python -m mingli_mcp      # dev entry
mingli-mcp                # after editable install

# Tests and coverage
pytest -q                 # run tests
pytest --cov=. --cov-report=term-missing

# Packaging & preflight
python -m pip install build twine
bash scripts/check_ready_to_publish.sh --build dist  # use a new output directory
```

## Coding Style & Naming Conventions
- Python 3.10+; PEP 8; 4-space indentation; UTF-8.
- Use type hints for public APIs; concise docstrings (first line summary).
- Naming: `snake_case` for functions/vars, `CamelCase` for classes, modules/dirs lowercase.
- Keep modules focused; new systems live under `mingli_mcp/systems/<name>/` and subclass `mingli_mcp.core.base_system.BaseFortuneSystem`.
- Avoid breaking public APIs; if necessary, update CLI, docs, and tests together.

## Testing Guidelines
- Framework: `pytest` (+ optional `pytest-cov`).
- Test files: `tests/test_*.py`; name tests by behavior, e.g. `test_bazi_element_balance`.
- Prefer fast, deterministic unit tests; use fixtures in `tests/conftest.py` if shared setup is needed.
- Cover new branches and error paths; target ≥80% coverage for changed code.

## Commit & Pull Request Guidelines
- Commits: imperative mood, concise subject. Optional prefixes used in history: `Fix:`, `Add:`, `Refactor:` (e.g., "Fix: Resolve MCP handshake issue").
- Scope in subject when helpful (e.g., `systems/bazi:`). Wrap body at ~72 chars; explain the why and notable tradeoffs.
- PRs: include clear description, linked issues (`#123`), test results, and docs updates (`docs/`, `README.md`) for user-facing changes. Include screenshots/log snippets when relevant.

## Security & Configuration Tips
- Do not commit secrets. Use `examples/config/.env.example` to document vars; keep `.env` in `.gitignore`.
- Prefer configuration via environment variables; log sensitive values only at safe levels.
- Before release, run `scripts/check_ready_to_publish.sh` and ensure tests pass.

