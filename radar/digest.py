"""Render the digest markdown from Claude's picks, or from scores alone as fallback."""
import re


def _authors(a):
    return ", ".join(a[:4]) + (" et al." if len(a) > 4 else "")


def _snippet(abstract, n=2):
    sents = re.split(r"(?<=[.!?])\s+", abstract or "")
    return " ".join(sents[:n])


def pick_topic(pk, paper, topics):
    """Topic a pick is shown under: Claude's choice when it names a real topic,
    otherwise the topic the ranking assigned."""
    return pk["topic"] if pk.get("topic") in topics else paper["why"]["topic"]


def cap_per_topic(picks, candidates, topics, per_topic):
    """Keep at most `per_topic` of Claude's picks in each topic, in its order."""
    by_id = {c["id"]: c for c in candidates}
    count, out = {}, []
    for pk in picks:
        p = by_id.get(pk.get("id"))
        if not p or p.get("explore"):
            out.append(pk)
            continue
        t = pick_topic(pk, p, topics)
        count[t] = count.get(t, 0) + 1
        if count[t] <= per_topic:
            out.append(pk)
    return out


def fallback_picks(candidates, size, topics=None, per_topic=None):
    ranked = [c for c in candidates if not c.get("explore")]
    if topics:
        picks = []
        for t in topics:
            picks += [c for c in ranked if c["why"]["topic"] == t][:per_topic]
    else:
        picks = ranked[:size]
    picks += [c for c in candidates if c.get("explore")]
    return {"overview": None,
            "picks": [{"id": c["id"], "tldr": _snippet(c["abstract"])} for c in picks]}


def _sections(picks, by_id, topics):
    """[(heading or None, [pick, ...])]: one section per topic, in interests.md
    order, then the exploration picks. Without topics, one unnamed section."""
    known = [pk for pk in picks if pk.get("id") in by_id]
    if not topics:
        return [(None, known)], []
    main = [pk for pk in known if not by_id[pk["id"]].get("explore")]
    explore = [pk for pk in known if by_id[pk["id"]].get("explore")]
    groups = {t: [] for t in topics}
    for pk in main:
        groups.setdefault(pick_topic(pk, by_id[pk["id"]], topics), []).append(pk)
    sections = [(t, pks) for t, pks in groups.items() if pks]
    if explore:
        sections.append(("🧭 Exploration", explore))
    return sections, [t for t in topics if not groups[t]]


def render(date, picks, candidates, fetched, owner, mode, topics=None):
    by_id = {c["id"]: c for c in candidates}
    lines = [f"@{owner} — your paper radar for **{date}**", ""]
    if picks.get("overview"):
        lines += [f"> {picks['overview']}", ""]
    if mode != "claude":
        lines += ["> ⚠️ Claude step unavailable today (usage limit, missing token or error) — "
                  "ranked by embeddings only, showing abstract snippets.", ""]
    n = 0
    sections, empty = _sections(picks["picks"], by_id, topics)
    for heading, pks in sections:
        if heading:
            lines += [f"## {heading}", ""]
        for pk in pks:
            p = by_id[pk["id"]]
            n += 1
            tag = " 🧭 *exploration pick*" if p.get("explore") and not topics else ""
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
    if empty:
        lines += [f"*Nothing worth your time today in: {', '.join(empty)}.*", ""]
    lines += ["---",
              f"<sub>{fetched} new papers ranked · tick boxes to train tomorrow's ranking · "
              "edit `interests.md` to steer topics</sub>"]
    return "\n".join(lines), n
