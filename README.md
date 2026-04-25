# Pipeline Doctor

Diagnose coding pipeline issues across your GitHub repos.

## What it checks

- **Broken imports** — scans `.py` files with `py_compile` to catch syntax/import errors
- **Missing deps** — checks `requirements.txt` for uninstalled Python packages
- **CI failures** — queries GitHub Actions API for recent failed workflow runs

## Usage

```bash
# Check CI health for all anuragg-saxenaa repos
python pipeline-doctor.py --ci-only

# Check a specific repo locally
python pipeline-doctor.py --local /path/to/repo

# Full local check (imports + deps)
python pipeline-doctor.py --local /path/to/repo
```

## Requirements

- Python 3.7+
- `gh` CLI authenticated (`gh auth login`)

## Exit codes

- `0` — all checks passed
- `1` — issues found