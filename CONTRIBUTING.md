# Contributing to Intercept Python SDK

Thanks for contributing to the Intercept Python SDK (`intercept-ai`). This guide covers how to set up a local environment, make changes, and open a pull request.

## Ways to contribute

- Report bugs or request features via [GitHub Issues](https://github.com/InterceptIt/python-sdk/issues)
- Improve documentation and examples
- Add or fix framework integrations (OpenAI, Anthropic, LangChain, LlamaIndex, MCP)
- Fix bugs and improve reliability (batching, retries, typing)

## Development setup

### Prerequisites

- Python 3.9+
- `pip` and preferably a virtual environment (`venv` or `uv`)

### Install

```bash
git clone https://github.com/InterceptIt/python-sdk.git
cd python-sdk
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Optional extras for integration work:

```bash
pip install -e ".[openai,anthropic,langchain,llamaindex]"
# or
pip install -e ".[all,dev]"
```

### Project layout

```
python-sdk/
├── src/intercept/   # SDK source
├── tests/           # Pytest suite
├── pyproject.toml   # Package metadata and tool config
└── README.md
```

## Making changes

1. Create a branch from `main`:
   ```bash
   git checkout -b feat/short-description
   ```
2. Make focused changes with clear intent.
3. Add or update tests under `tests/`.
4. Run lint, typecheck, and tests (see below).
5. Open a pull request against `main`.

### Commit messages

Use [Conventional Commits](https://www.conventionalcommits.org/):

- `feat:` new capability
- `fix:` bug fix
- `docs:` documentation only
- `refactor:` internal change with no API shift
- `test:` tests only
- `chore:` tooling, deps, CI

Examples: `feat: add session_id to spans`, `fix: handle empty flush buffer`.

## Quality checks

```bash
# Lint
ruff check src tests

# Type check
mypy src

# Tests
pytest
```

With coverage:

```bash
pytest --cov=intercept --cov-report=term-missing
```

## Pull requests

- Keep PRs small and focused on one change.
- Describe **why** the change is needed and how to verify it.
- Link related issues (`Fixes #123`).
- Do not include secrets, API keys, or local `.env` files.
- Ensure CI (lint, types, tests) passes before requesting review.

## Code style

- Match existing patterns in `src/intercept/`.
- Prefer typed public APIs; keep `mypy` strict mode happy.
- Fail silently in production paths where the SDK must not crash host apps.
- Line length: 100 (Ruff).

## Reporting security issues

Do not open a public issue for security vulnerabilities. Email the maintainers or use the repository’s private security reporting channel if available.

## License

By contributing, you agree that your contributions are licensed under the [Apache License 2.0](LICENSE).
