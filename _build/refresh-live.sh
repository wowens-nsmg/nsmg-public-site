#!/bin/zsh
# Monthly refresh of the "Up next — live" and "New on demand" sections.
# 1. Reads nsmgprod READ-ONLY with the sf CLI (SOQL SELECTs only; nothing is written to Salesforce):
#    upcoming ILT sessions by the ILT Event Series field, and the most recent active vILT learning plans.
# 2. Rewrites _build/live.json (past sessions dropped) and the course thumbnails in images/on-demand/.
# 3. Rebuilds the pages (the live section is left out entirely when nothing is upcoming).
# 4. Shows what changed. It does NOT commit or push: review, then publish yourself.
#
# Usage:  NSMG_CONTACT_EMAIL='address shown on the site' _build/refresh-live.sh [--org nsmgprod]
set -euo pipefail
cd "$(dirname "$0")/.."
ORG=nsmgprod
[[ "${1:-}" == "--org" && -n "${2:-}" ]] && ORG="$2"

command -v sf >/dev/null || { echo "The Salesforce CLI (sf) is not installed."; exit 1; }
[[ -n "${NSMG_CONTACT_EMAIL:-}" ]] || { echo "Set NSMG_CONTACT_EMAIL first (the email shown on the site); nothing was changed."; exit 1; }
sf org display -o "$ORG" --json >/dev/null 2>&1 || { echo "sf is not logged in to '$ORG'. Run: sf org login web -a $ORG"; exit 1; }

echo "== Reading $ORG (read-only)"
python3 _build/sync_live.py --org "$ORG"
echo
echo "== Rebuilding pages"
python3 _build/build.py
echo
echo "== What changed"
git --no-pager status --short
git --no-pager diff --stat
echo
git --no-pager diff --color=always -- _build/live.json | cat
echo
echo "Review the pages locally (python3 -m http.server, then open http://localhost:8000/ and /live-ce/)."
echo "To publish:  git add -A && git commit -m \"Refresh live sessions and on demand\" && git push"
