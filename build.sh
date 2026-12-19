#!/usr/bin/env bash
# Régénère tous les livrables du plan dans output/.
# Prérequis : python3, Google Chrome (ou Chromium). Optionnels : pandoc + python-docx (Word), swift (vérification du PDF).
set -euo pipefail
cd "$(dirname "$0")"
OUT="output"
mkdir -p "$OUT"

python3 scripts/plan.py "$OUT"          # Markdown du plan
python3 scripts/plan_json.py "$OUT"     # données JSON + icônes + page HTML générique (scripts/modele/plan.html)

# PDF depuis le HTML (impression A4 paysage définie dans le CSS).
# --allow-file-access-from-files : la page lit ses données JSON en file://
CHROME="${CHROME:-}"
if [ -z "$CHROME" ]; then
  for c in "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" google-chrome chromium chromium-browser; do
    if command -v "$c" >/dev/null 2>&1 || [ -x "$c" ]; then CHROME="$c"; break; fi
  done
fi
if [ -n "$CHROME" ]; then
  "$CHROME" --headless=new --disable-gpu --allow-file-access-from-files --no-pdf-header-footer --virtual-time-budget=8000 \
    --print-to-pdf="$OUT/plan-olne-theux-olne.pdf" "file://$PWD/$OUT/plan-olne-theux-olne.html" 2>/dev/null
else
  echo "Chrome introuvable : PDF non régénéré (définir CHROME=/chemin/vers/chrome)." >&2
fi

# Word depuis le Markdown, puis mise en forme (charte Nutricairn). Optionnel : sans pandoc, on continue.
if command -v pandoc >/dev/null 2>&1; then
  pandoc "$OUT/plan-olne-theux-olne.md" -o "$OUT/plan-olne-theux-olne.docx" --reference-doc=scripts/reference.docx
  python3 scripts/docx_post.py "$OUT/plan-olne-theux-olne.docx"
else
  echo "pandoc introuvable : Word non régénéré (brew install pandoc)." >&2
fi

# Vérifications automatiques (typographie, données, icônes, calendrier sur une page du PDF)
python3 scripts/verifier.py "$OUT"

echo "OK : livrables à jour dans $OUT/"
