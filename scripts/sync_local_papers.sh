#!/usr/bin/env bash
# Add arXiv ids of PDFs in your local Papers folder as strong likes, then push.
# Usage: scripts/sync_local_papers.sh [papers_dir]
set -euo pipefail
dir="${1:-$HOME/Documents/Papers}"
repo="$(cd "$(dirname "$0")/.." && pwd)"
ids_file="$repo/state/seed_ids.txt"

git -C "$repo" pull -q --rebase
added=0
while IFS= read -r id; do
  if ! grep -qxE "!?$id" "$ids_file"; then
    echo "$id" >> "$ids_file"; echo "+ $id"; added=$((added + 1))
  fi
done < <(find "$dir" -name '*.pdf' -exec basename {} \; \
         | grep -oE '^[0-9]{4}\.[0-9]{4,5}' | sort -u)

if [ "$added" -gt 0 ]; then
  git -C "$repo" add state/seed_ids.txt
  git -C "$repo" commit -qm "Seed $added papers from local folder"
  git -C "$repo" push -q
  echo "Pushed $added new seed papers."
else
  echo "No new papers."
fi
