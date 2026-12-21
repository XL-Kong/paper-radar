"""Render the digest markdown from Claude's picks, or from scores alone as fallback."""
import re


def _authors(a):
    return ", ".join(a[:4]) + (" et al." if len(a) > 4 else "")


def _snippet(abstract, n=2):
    sents = re.split(r"(?<=[.!?])\s+", abstract or "")
    return " ".join(sents[:n])


def fallback_picks(candidates, size):
    picks = [c for c in candidates if not c.get("explore")][:size]
    picks += [c for c in candidates if c.get("explore")]
    return {"overview": None,
            "picks": [{"id": c["id"], "tldr": _snippet(c["abstract"])} for c in picks]}


def render(date, picks, candidates, fetched, owner, mode):
    by_id = {c["id"]: c for c in candidates}
    lines = [f"@{owner} — your paper radar for **{date}**", ""]
    if picks.get("overview"):
        lines += [f"> {picks['overview']}", ""]
    if mode != "claude":
        lines += ["> ⚠️ Claude step unavailable today (usage limit, missing token or error) — "
                  "ranked by embeddings only, showing abstract snippets.", ""]
    n = 0
    for pk in picks["picks"]:
        p = by_id.get(pk["id"])
        if not p:
            continue
        n += 1
        tag = " 🧭 *exploration pick*" if p.get("explore") else ""
        venue = f" · {p['venue'][:80]}" if p.get("venue") else ""
        tags = " ".join(f"`{t}`" for t in pk.get("tags", []))
        lines += [f"### {n}. [{p['title']}]({p['url']}){tag}",
                  f"<sub>{_authors(p.get('authors', []))}{venue} · score {p['score']} · "
                  f"best topic: {p['why']['topic']}</sub> {tags}", ""]
        if pk.get("tldr"):
            lines += [f"**TL;DR** {pk['tldr']}", ""]
        if pk.get("why"):
            lines += [f"**Why it matters to you** {pk['why']}", ""]
        if pk.get("insight"):
            lines += [f"**Key insight** {pk['insight']}", ""]
        lines += [f"- [ ] 👍 more like this <!--fb:like:{p['id']}-->",
                  f"- [ ] 👎 less like this <!--fb:dislike:{p['id']}-->", ""]
    lines += ["---",
              f"<sub>{fetched} new papers ranked · tick boxes to train tomorrow's ranking · "
              "edit `interests.md` to steer topics</sub>"]
    return "\n".join(lines), n
