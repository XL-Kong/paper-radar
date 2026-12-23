"""Entry point.

  python -m radar.main prepare   # feedback + fetch + rank -> work/candidates.json
  python -m radar.main publish   # Claude picks (or fallback) -> digest file + GitHub issue
  python -m radar.main weekly    # last 7 days of feedback -> work/feedback_week.md
"""
import datetime as dt
import os
import random
import time
import sys

from . import digest, feedback, rank, sources
from .common import (CANDIDATES, DIGESTED, DIGESTS, PICKS, SEED_IDS, SEEDS, SEEN,
                     append_jsonl, config, load_json, load_jsonl, save_json, today, topics)


def sync_seeds(cfg):
    """Turn ids listed in seed_ids.txt into seed likes (title + abstract from arXiv)."""
    wanted = [l.strip() for l in SEED_IDS.read_text().splitlines()
              if l.strip() and not l.startswith(("#", "!"))] if SEED_IDS.exists() else []
    have = {s["arxiv_id"] for s in load_jsonl(SEEDS)}
    new = [i for i in wanted if i not in have]
    if new:
        try:
            rows = sources.arxiv_by_ids(new)
        except Exception as e:  # retried next run; never block the digest
            print(f"Seed sync skipped: {e}")
            return
        for r in rows:
            r.update(date=today().isoformat(), weight=cfg["seed_like_boost"])
        append_jsonl(SEEDS, rows)
        print(f"Added {len(rows)} seed papers")
        time.sleep(3)


def prepare():
    cfg = config()
    t = today()
    sync_seeds(cfg)

    likes, dislikes = feedback.collect(load_jsonl(DIGESTED))
    likes += load_jsonl(SEEDS)
    print(f"Feedback: {len(likes)} likes (incl. seeds), {len(dislikes)} dislikes")

    names = [n for n, _ in topics()]
    grouped = bool(cfg.get("group_by_topic")) and len(names) > 1

    papers = sources.arxiv_recent(cfg["arxiv"])
    print(f"arXiv: {len(papers)}")
    ads = sources.ads_recent(cfg.get("ads"))
    print(f"ADS: {len(ads)}")
    seen = load_json(SEEN, {})
    feedback_ids = {p["id"] for p in likes + dislikes}
    papers = [p for p in sources.merge(papers + ads)
              if p["id"] not in seen and p["id"] not in feedback_ids and p["abstract"]]
    print(f"New after dedupe: {len(papers)}")

    if papers:
        rank.score(papers, topics(), likes, dislikes, cfg, t)
        if grouped:
            top = rank.top_per_topic(papers, names, cfg["per_topic_candidates"])
            chosen = {p["id"] for p in top}
            rest = [p for p in papers[:150] if p["id"] not in chosen]
        else:
            n = cfg["claude_candidates"]
            top, rest = papers[:n], papers[n:150]
        sources.s2_enrich(top)  # venue/citations for Claude's context only
        rng = random.Random(t.isoformat())
        explore = rng.sample(rest, min(cfg["explore_slots"], len(rest)))
        for p in explore:
            p["explore"] = True
        candidates = top + explore
    else:
        candidates = []

    for p in papers:
        seen[p["id"]] = t.isoformat()
    cutoff = (t - dt.timedelta(days=120)).isoformat()
    save_json(SEEN, {k: v for k, v in seen.items() if v >= cutoff})
    out = {"date": t.isoformat(), "fetched": len(papers),
           "digest_size": cfg["digest_size"], "papers": candidates}
    if grouped:   # the prompt and the digest switch to per-topic mode on these keys
        out.update(topics=names, per_topic_picks=cfg["per_topic_picks"])
    save_json(CANDIDATES, out)
    print(f"Wrote {len(candidates)} candidates")


def _valid_picks(candidates):
    if not PICKS.exists():
        return None
    try:
        picks = load_json(PICKS, None)
        ids = {c["id"] for c in candidates}
        picks["picks"] = [p for p in picks["picks"] if p.get("id") in ids]
        return picks if picks["picks"] else None
    except (ValueError, KeyError, TypeError):
        return None


def publish():
    cfg = config()
    data = load_json(CANDIDATES, None)
    if not data or not data["papers"]:
        print("No new candidates today; no issue opened.")
        return
    cands = data["papers"]
    picks = _valid_picks(cands)
    mode = "claude" if picks else "fallback"
    topic_names, per_topic = data.get("topics"), data.get("per_topic_picks")
    if not picks:
        picks = digest.fallback_picks(cands, cfg["digest_size"], topic_names, per_topic)
    elif topic_names:
        picks["picks"] = digest.cap_per_topic(picks["picks"], cands, topic_names, per_topic)
    # Exploration picks are always shown, even if Claude dropped them.
    picked = {p["id"] for p in picks["picks"]}
    picks["picks"] += [{"id": c["id"], "tldr": digest._snippet(c["abstract"])}
                       for c in cands if c.get("explore") and c["id"] not in picked]

    owner = os.environ.get("GITHUB_REPOSITORY_OWNER", "me")
    body, n = digest.render(data["date"], picks, cands, data["fetched"], owner, mode,
                            topic_names)
    DIGESTS.mkdir(exist_ok=True)
    (DIGESTS / f"{data['date']}.md").write_text(body + "\n")

    shown = {p["id"] for p in picks["picks"]}
    append_jsonl(DIGESTED, [{"id": c["id"], "arxiv_id": c.get("arxiv_id"), "title": c["title"],
                             "abstract": c["abstract"], "date": data["date"]}
                            for c in cands if c["id"] in shown])
    if os.environ.get("DRY_RUN"):
        print(body)
        return
    feedback.ensure_label()
    title = f"📡 Paper radar · {data['date']} · {n} papers" + ("" if mode == "claude" else " (no-LLM)")
    print(feedback.open_issue(title, body))
    feedback.close_old(cfg["close_issues_after_days"])


def weekly():
    """Summarize the last 7 days of feedback for Claude's interests.md proposal."""
    likes, dislikes = feedback.collect(load_jsonl(DIGESTED))
    since = (today() - dt.timedelta(days=7)).isoformat()
    likes = [p for p in likes if p["date"] >= since]
    dislikes = [p for p in dislikes if p["date"] >= since]
    out = ["# Feedback, last 7 days", ""]
    for name, rows in (("Liked", likes), ("Disliked", dislikes)):
        out += [f"## {name} ({len(rows)})", ""]
        out += [f"- **{r['title']}** — {r['abstract'][:400]}" for r in rows] + [""]
    path = CANDIDATES.parent / "feedback_week.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text("\n".join(out))
    print(f"{len(likes)} likes, {len(dislikes)} dislikes this week")
    # Tell the workflow whether there is anything worth sending to Claude.
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"has_feedback={'true' if likes or dislikes else 'false'}\n")


if __name__ == "__main__":
    {"prepare": prepare, "publish": publish, "weekly": weekly}[sys.argv[1]]()
