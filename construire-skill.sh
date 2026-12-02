#!/usr/bin/env bash
# Construit dist/passerelle-prospection.zip, à importer dans Claude (Réglages → Capacités → Skills).
set -euo pipefail
cd "$(dirname "$0")"
rm -rf dist/passerelle-prospection && mkdir -p dist/passerelle-prospection/scripts
cp skill/SKILL.md dist/passerelle-prospection/
cp -r src/passerelle dist/passerelle-prospection/scripts/
find dist -name __pycache__ -prune -exec rm -rf {} +
python3 -c "import shutil; shutil.make_archive('dist/passerelle-prospection', 'zip', 'dist', 'passerelle-prospection')"
echo "dist/passerelle-prospection.zip"
