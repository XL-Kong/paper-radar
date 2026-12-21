"""Shared paths, config and small JSON helpers."""
import datetime as dt
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state"
WORK = ROOT / "work"          # per-run scratch, not committed
DIGESTS = ROOT / "digests"

SEEN = STATE / "seen.json"              # {paper_id: first-seen date}
DIGESTED = STATE / "digested.jsonl"     # papers shown in a digest (with abstract, for feedback)
SEEDS = STATE / "seeds.jsonl"           # strong likes from the local Papers folder
SEED_IDS = STATE / "seed_ids.txt"       # arXiv ids waiting to be turned into seeds

CANDIDATES = WORK / "candidates.json"   # what Claude reads
PICKS = WORK / "claude_picks.json"      # what Claude writes


def config():
    return yaml.safe_load((ROOT / "config.yaml").read_text())


def today():
    return dt.datetime.now(dt.timezone.utc).date()


def load_json(path, default):
    return json.loads(path.read_text()) if path.exists() else default


def save_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")


def load_jsonl(path):
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()]


def append_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def topics():
    """`## ` sections of interests.md, except Preferences, as (name, text)."""
    out, name, buf = [], None, []
    for line in (ROOT / "interests.md").read_text().splitlines():
        if line.startswith("## "):
            if name:
                out.append((name, " ".join(buf).strip()))
            name, buf = line[3:].strip(), []
        elif name:
            buf.append(line.strip())
    if name:
        out.append((name, " ".join(buf).strip()))
    return [(n, t) for n, t in out if n.lower() != "preferences" and t]
