#!/usr/bin/env bash
# Validate the committed release. Optional build never uploads or reuses old files.
set -euo pipefail
cd "$(dirname "$0")/.."
case "$#:${1:-}" in
    0:|2:--build) ;;
    *) echo "Usage: $0 [--build NEW_DIRECTORY]" >&2; exit 2 ;;
esac
python_bin="${PYTHON:-python3}"
commit=$(git rev-parse --verify HEAD)
if ! git diff --quiet "$commit" -- mingli_mcp pyproject.toml server.json package.json package-lock.json MANIFEST.in README.md LICENSE requirements.txt examples; then
    echo "Release inputs have uncommitted changes. This check uses only committed files." >&2
    exit 1
fi
if git ls-tree -r --name-only "$commit" | grep -E '(^|/)(\.env|\.pypirc)$|^mingli_mcp/systems/bazi/lib/'; then
    echo "Unexpected private configuration or vendored source in release tree." >&2
    exit 1
fi
if git grep -q -E 'pypi-[A-Za-z0-9_-]{40,}' "$commit" -- '*.py' '*.toml'; then
    echo "Possible PyPI credential in release inputs." >&2
    exit 1
else
    code=$?
    if [[ $code != 1 ]]; then exit "$code"; fi
fi

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/source"
git archive "$commit" | LC_ALL=C tar -xf - -C "$work/source"
"$python_bin" - "$work/source" <<'PY'
import ast, json, sys
from pathlib import Path

root = Path(sys.argv[1])
for name in ('LICENSE', 'README.md', 'pyproject.toml', 'MANIFEST.in', 'requirements.txt',
             'mingli_mcp/cli.py', 'mingli_mcp/__main__.py'):
    if not (root / name).is_file():
        sys.exit(f'Missing {name}')
tree = ast.parse((root / 'mingli_mcp/__init__.py').read_text(encoding='utf-8'))
version = next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == '__version__' for t in node.targets))
for name in ('server.json', 'package.json', 'package-lock.json'):
    data = json.loads((root / name).read_text(encoding='utf-8'))
    if data['version'] != version or (name == 'package-lock.json' and data['packages']['']['version'] != version):
        sys.exit(f'{name} differs from mingli_mcp {version}')
print(f'Checked mingli-mcp {version}')
PY
echo "Commit $commit"
if [[ $# == 0 ]]; then exit 0; fi
if [[ -e $2 || -L $2 ]]; then
    echo "Output path already exists. Choose a new directory." >&2
    exit 1
fi
"$python_bin" -m build --installer "${BUILD_INSTALLER:-pip}" "$work/source" --outdir "$work/artifacts"
"$python_bin" -m twine check "$work/artifacts"/*
"$python_bin" - "$work/artifacts" "$commit" <<'PY'
import subprocess, sys, tarfile, zipfile
from pathlib import Path

dist = Path(sys.argv[1])
paths = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', sys.argv[2], 'mingli_mcp'],
                                text=True).splitlines()
wheel, = dist.glob('*.whl')
source, = dist.glob('*.tar.gz')
with zipfile.ZipFile(wheel) as archive:
    modules = [name for name in archive.namelist() if '.dist-info/' not in name]
with tarfile.open(source) as archive:
    packaged = [file.name.partition('/')[2] for file in archive if file.isfile()]
for filename, files in ((wheel, modules), (source, [n for n in packaged if n.startswith('mingli_mcp/')])):
    if sorted(files) != sorted(paths):
        sys.exit(f'{filename.name} differs from Git (including duplicates): {set(files) ^ set(paths)}')
    print(f'Checked {len(files)} package files in {filename.name}')
PY
mkdir -- "$2"
cp "$work/artifacts"/* "$2/"
