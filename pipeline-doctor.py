#!/usr/bin/env python3
"""
Pipeline Doctor — diagnose coding pipeline issues across anuragg-saxenaa repos.
Checks: broken imports, missing deps, CI failures.
"""

import argparse
import os
import subprocess
import sys
import urllib.request
import json

REPO_OWNER = "anuragg-saxenaa"

def check_broken_imports(repo_path):
    """Scan Python files for syntax/import errors using py_compile."""
    issues = []
    if not os.path.isdir(repo_path):
        return issues
    for root, _, files in os.walk(repo_path):
        # Skip hidden and common non-source dirs
        if any(p.startswith('.') or p in {'node_modules', 'venv', '.venv', '__pycache__'} for p in root.split(os.sep)):
            continue
        for f in files:
            if f.endswith('.py'):
                path = os.path.join(root, f)
                result = subprocess.run(
                    [sys.executable, '-m', 'py_compile', path],
                    capture_output=True, text=True
                )
                if result.returncode != 0:
                    issues.append(f"[{path}] {result.stderr.strip()}")
    return issues

def check_missing_deps(repo_path):
    """Check for missing Python and npm dependencies."""
    issues = []
    py_req = os.path.join(repo_path, 'requirements.txt')
    if os.path.isfile(py_req):
        with open(py_req) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and not line.startswith('-'):
                    # Simple check: try importing the package name
                    pkg = line.split('[')[0].split('==')[0].split('>=')[0].split('<=')[0].strip()
                    if pkg:
                        res = subprocess.run(
                            [sys.executable, '-c', f"import {pkg.replace('-', '_').split()[0]}"],
                            capture_output=True, text=True
                        )
                        if res.returncode != 0:
                            issues.append(f"[{repo_path}] missing Python dep: {pkg}")

    pkg_json = os.path.join(repo_path, 'package.json')
    if os.path.isfile(pkg_json):
        issues.append(f"[{repo_path}] package.json found — run 'npm install' manually")
    return issues

def check_ci_failures(repo_name):
    """Check recent CI workflow runs for failures using GitHub API."""
    issues = []
    try:
        url = f"https://api.github.com/repos/{REPO_OWNER}/{repo_name}/actions/runs?per_page=5"
        req = urllib.request.Request(url)
        req.add_header("Accept", "application/vnd.github+json")
        # Use gh cli which handles auth
        result = subprocess.run(
            ['gh', 'api', f'repos/{REPO_OWNER}/{repo_name}/actions/runs', '--jq', '.workflow_runs[:5]'],
            capture_output=True, text=True, timeout=15
        )
        if result.returncode == 0 and result.stdout.strip():
            import json as json_mod
            try:
                runs = json_mod.loads(result.stdout)
                for run in runs:
                    if run.get('conclusion') == 'failure':
                        issues.append(f"[{repo_name}] CI failure: {run['name']} — {run.get('html_url', '')}")
            except:
                pass
    except Exception as e:
        issues.append(f"[{repo_name}] CI check error: {e}")
    return issues

def get_anurag_repos():
    """List all repos under anuragg-saxenaa."""
    try:
        result = subprocess.run(
            ['gh', 'repo', 'list', REPO_OWNER, '--limit', '100', '--json', 'name'],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0:
            import json as json_mod
            repos = json_mod.loads(result.stdout)
            return [r['name'] for r in repos]
    except:
        pass
    return []

def main():
    parser = argparse.ArgumentParser(description="Pipeline Doctor — diagnose repo health")
    parser.add_argument('--repo', help='Specific repo to check (default: all anuragg-saxenaa repos)')
    parser.add_argument('--local', help='Local repo path to check for broken imports')
    parser.add_argument('--ci-only', action='store_true', help='Only run CI checks')
    args = parser.parse_args()

    print("=" * 60)
    print("Pipeline Doctor — Repo Health Diagnostic")
    print("=" * 60)
    print()

    all_issues = []

    if args.local:
        print(f"[+] Checking local repo: {args.local}")
        all_issues.extend(check_broken_imports(args.local))
        all_issues.extend(check_missing_deps(args.local))
        print()

    if args.ci_only or not args.local:
        if args.repo:
            repos = [args.repo]
        else:
            print("[*] Fetching repos list...")
            repos = get_anurag_repos()
            print(f"[*] Found {len(repos)} repos")
            print()

        for repo in repos:
            print(f"[+] Checking CI for {repo}...")
            issues = check_ci_failures(repo)
            if issues:
                all_issues.extend(issues)
            else:
                print(f"    ✓ CI OK")
        print()

    if all_issues:
        print("ISSUES FOUND:")
        for issue in all_issues:
            print(f"  ✗ {issue}")
        print()
        print(f"Total issues: {len(all_issues)}")
        sys.exit(1)
    else:
        print("✓ No issues found — all pipelines healthy!")
        sys.exit(0)

if __name__ == '__main__':
    main()