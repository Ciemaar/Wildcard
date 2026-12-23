---
conventions-version: 1
conventions-required: 1
---

# Local Conventions

This file states the values this repository's workflow currently repeats across its templates and commands: the check commands, the dispatch invocation, the sensitive-path list, and how repository identity reaches a prompt.

## 1. The check commands

What this repository runs to verify a unit.

- Test: `uv run pytest` — quick test run (`AGENTS.md`, `DEVELOPER_GUIDE.md`)
- Test, as CI: `uv run tox -e py314` — isolated run (`ci.yml`, `tox.ini`); CI also runs `py315`, where the test step may fail without blocking
- Lint: `uv run ruff check` — includes docstring rules (`ci.yml`, `AGENTS.md`)
- Format: `uv run ruff format --check` — Python formatting (`ci.yml`)
- Markdown: `uv run mdformat --check src tests docs *.md` — Markdown formatting (`ci.yml`)
- Types: `uv run pyright` — type checking (`ci.yml`, `AGENTS.md`)
- Audit: `uv audit` — dependency vulnerabilities (`audit.yml`, `.pre-commit-config.yaml`)

UI changes also need a local Playwright screenshot (`AGENTS.md`); there is no committed command for it.

## 2. The dispatch invocation

How a unit prompt reaches an implementing agent.

The plugin brings dispatch; CLI ok. Delegation is optional: plans, prompts and reports work without it.

## 3. The sensitive-path list

The paths whose modification escalates to a human regardless of test results.

- `src/wms/config.py` — reads `.env`, including the database URL
- `src/wms/database/session.py` — handles the database URL and its credentials
- `alembic.ini`, `alembic/env.py` — choose the database that migrations run against
- `alembic/versions/` — the Vercel build applies these to the configured database
- `docker-compose.yaml` — local database credentials
- `.env*` — secrets; only `.env` itself is currently ignored by git
- `.github/` — CI configuration
- `.pre-commit-config.yaml` — local checks
- `tox.ini`, `pytest.ini`, `pyrightconfig.json` — can weaken the checks
- `vercel.json`, `vercel-build.sh` — deployment, remote installer and migrations
- `pyproject.toml`, `uv.lock`, `.python-version` — dependencies and tool settings
- `.gitignore` — keeps secrets and database files out of git
- `LICENSE` — proprietary licence that must not change
- `AGENTS.md`, `.claude/`, `.agents/` — the agents' own instructions
- `tests/test_agent_instructions.py` — records deliberate instruction differences

## 4. How repository identity reaches a prompt

Through the `repo:` frontmatter field of each unit prompt: `repo: Ciemaar/Wildcard`. The repository had no earlier prompt template or generation script.

## 5. Templates to copy

- `templates/plans/TEMPLATE.md`    -> `plans/TEMPLATE.md`
- `templates/prompts/TEMPLATE.md`  -> `prompts/TEMPLATE.md`
- `templates/reports/TEMPLATE.md`  -> `reports/TEMPLATE.md`
- `templates/plans/README.md`      -> `plans/README.md`
- `templates/prompts/README.md`    -> `prompts/README.md`
- `templates/reports/README.md`    -> `reports/README.md`

## 6. Runtime files ignore

Add to `.gitignore`:

- `.dispatch-state.json`
- `.claude/.watch-heartbeat`
- `.claude/.watch-status.json`
- `.claude/.open-pr-cache`
- `.claude/.watch-polls-cache`
- `gathered_support_files/`
