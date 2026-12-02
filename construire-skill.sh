#!/usr/bin/env bash
# Construit dist/passerelle.zip, à importer dans Claude (Réglages → Capacités → Skills).
set -euo pipefail
cd "$(dirname "$0")"
rm -rf dist/passerelle && mkdir -p dist/passerelle/scripts
cp skill/SKILL.md dist/passerelle/
cp -r skill/references dist/passerelle/
cp -r src/passerelle dist/passerelle/scripts/
# Gabarit Word de la société : hors du dépôt public (logo, pied de page), ajouté seulement au paquet.
GABARIT="${GABARIT:-donnees/modeles/gabarit-dossier-audensiel.docx}"
if [ -f "$GABARIT" ]; then
  cp "$GABARIT" dist/passerelle/scripts/passerelle/gabarit_dossier.docx
else
  echo "Attention : pas de gabarit ($GABARIT), la commande dossier demandera --gabarit" >&2
fi
find dist -name __pycache__ -prune -exec rm -rf {} +
python3 -c "import shutil; shutil.make_archive('dist/passerelle', 'zip', 'dist', 'passerelle')"
# Plugin (skill + commandes) : à importer dans Claude, Personnaliser → Plugins → Ajouter → Importer un plugin.
rm -rf dist/plugin && mkdir -p dist/plugin/skills
cp -r plugin/.claude-plugin plugin/commands dist/plugin/
cp -r dist/passerelle dist/plugin/skills/passerelle
python3 -c "import shutil; shutil.make_archive('dist/passerelle-plugin', 'zip', 'dist/plugin')"
echo "dist/passerelle.zip (skill seule)"
echo "dist/passerelle-plugin.zip (plugin)"
