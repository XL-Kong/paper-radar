"""Fetch candidate papers from arXiv, NASA ADS and Semantic Scholar.

Every source returns dicts with the same keys:
  id, arxiv_id, title, abstract, authors, url, published, categories, venue, source
`id` is "arxiv:<id>" whenever an arXiv id is known so sources dedupe on it.
"""
import datetime as dt
import os
import re
import time
import xml.etree.ElementTree as ET

import requests

UA = {"User-Agent": "paper-radar/1.0 (personal research digest)"}


def _get(url, params, tries=5, **kw):
    """GET with backoff: arXiv often answers 429/503 to shared CI IPs."""
    headers = kw.pop("headers", UA)
    for i in range(tries):
        r = requests.get(url, params=params, headers=headers, timeout=120, **kw)
        if r.status_code not in (429, 500, 502, 503, 504) or i == tries - 1:
            r.raise_for_status()
            return r
        wait = int(r.headers.get("Retry-After", 0) or 0) or 15 * 2 ** i
        print(f"{url}: HTTP {r.status_code}, retrying in {wait}s")
        time.sleep(min(wait, 120))


def _clean(s):
    return " ".join((s or "").split())


RSS_NS = {"dc": "http://purl.org/dc/elements/1.1/", "arxiv": "http://arxiv.org/schemas/atom"}


def _arxiv_rss(categories):
    """Today's announcement (new + cross-lists). The RSS host tolerates CI IPs,
    unlike export.arxiv.org which answers GitHub runners with 429."""
    r = _get(f"https://rss.arxiv.org/rss/{'+'.join(categories)}", {})
    papers = []
    for it in ET.fromstring(r.content).iter("item"):
        if it.findtext("arxiv:announce_type", "", RSS_NS) not in ("new", "cross"):
            continue
        aid = re.sub(r"v\d+$", "", it.findtext("link").rsplit("/abs/", 1)[-1])
        desc = it.findtext("description") or ""
        papers.append({
            "id": f"arxiv:{aid}",
            "arxiv_id": aid,
            "title": _clean(it.findtext("title")),
            "abstract": _clean(desc.split("Abstract:", 1)[-1]),
            "authors": [a.strip() for a in (it.findtext("dc:creator", "", RSS_NS)).split(",") if a.strip()],
            "url": f"https://arxiv.org/abs/{aid}",
            "published": dt.date.today().isoformat(),
            "categories": [c.text for c in it.findall("category")],
            "venue": "",
            "source": "arxiv",
        })
    return papers


def arxiv_recent(cfg):
    out = _arxiv_rss(cfg["full_categories"]) if cfg.get("full_categories") else []
    if cfg.get("filtered_categories") and cfg.get("filter_phrases"):
        time.sleep(3)
        # Whole-word match (optional plural) so "spectra" doesn't catch "spectral graph".
        pat = re.compile("|".join(rf"\b{re.escape(ph)}s?\b" for ph in cfg["filter_phrases"]), re.I)
        out += [p for p in _arxiv_rss(cfg["filtered_categories"])
                if pat.search(f"{p['title']} {p['abstract']}")]
    return out


def arxiv_by_ids(ids):
    """Title and abstract for specific arXiv ids (seed papers): NASA ADS when a
    token is set, otherwise Semantic Scholar (no key needed)."""
    if not ids:
        return []
    token = os.environ.get("ADS_API_TOKEN")
    if not token:
        return _s2_by_ids(ids)
    q = "identifier:(" + " OR ".join(f'"arXiv:{i}"' for i in ids) + ")"
    r = _get("https://api.adsabs.harvard.edu/v1/search/query",
             {"q": q, "rows": len(ids) * 2, "fl": "title,abstract,identifier"},
             headers={**UA, "Authorization": f"Bearer {token}"})
    out, wanted = [], set(ids)
    for d in r.json()["response"]["docs"]:
        aid = next((i.split(":", 1)[1] for i in d.get("identifier", [])
                    if i.lower().startswith("arxiv:") and i.split(":", 1)[1] in wanted), None)
        if aid and d.get("abstract"):
            wanted.discard(aid)
            out.append({"id": f"arxiv:{aid}", "arxiv_id": aid,
                        "title": _clean((d.get("title") or [""])[0]),
                        "abstract": _clean(d["abstract"])})
    return out


def _s2_by_ids(ids):
    r = requests.post("https://api.semanticscholar.org/graph/v1/paper/batch",
                      params={"fields": "title,abstract,externalIds"},
                      json={"ids": [f"ARXIV:{i}" for i in ids]}, headers=UA, timeout=60)
    r.raise_for_status()
    out = []
    for d in r.json():
        aid = ((d or {}).get("externalIds") or {}).get("ArXiv")
        if aid and d.get("abstract"):
            out.append({"id": f"arxiv:{aid}", "arxiv_id": aid,
                        "title": _clean(d.get("title")), "abstract": _clean(d["abstract"])})
    return out


def ads_recent(cfg):
    """Refereed journal papers from NASA ADS (astronomy/physics). Optional:
    skipped without an `ads:` config section or an ADS_API_TOKEN secret."""
    token = os.environ.get("ADS_API_TOKEN")
    if not cfg or not token:
        print("ADS: not configured, skipping")
        return []
    journals = " OR ".join(f'"{j}"' for j in cfg["journals"])
    terms = " OR ".join(f'"{t}"' for t in cfg["query_terms"])
    q = (f"entdate:[NOW-{cfg['lookback_days']}DAYS TO NOW] property:refereed "
         f"bibstem:({journals}) abs:({terms})")
    try:
        r = _get("https://api.adsabs.harvard.edu/v1/search/query",
                 {"q": q, "rows": cfg["max_results"], "sort": "date desc",
                  "fl": "bibcode,title,abstract,author,pub,identifier,pubdate"},
                 tries=3, headers={**UA, "Authorization": f"Bearer {token}"})
    except requests.RequestException as e:
        # ADS often times out (504), most of all on Mondays. Never lose the arXiv
        # digest for it: lookback_days re-covers the gap on the next run.
        print(f"ADS skipped today: {e}")
        return []
    out = []
    for d in r.json()["response"]["docs"]:
        aid = next((i.split(":", 1)[1] for i in d.get("identifier", [])
                    if i.lower().startswith("arxiv:")), None)
        out.append({
            "id": f"arxiv:{aid}" if aid else f"ads:{d['bibcode']}",
            "arxiv_id": aid,
            "title": _clean((d.get("title") or [""])[0]),
            "abstract": _clean(d.get("abstract")),
            "authors": d.get("author", []),
            "url": f"https://ui.adsabs.harvard.edu/abs/{d['bibcode']}",
            "published": d.get("pubdate", "")[:7],
            "categories": [],
            "venue": d.get("pub", ""),
            "source": "ads",
        })
    return out


def s2_enrich(papers):
    """Best effort: add Semantic Scholar venue and citation count. Never fails the run."""
    ids = [f"ARXIV:{p['arxiv_id']}" for p in papers if p.get("arxiv_id")]
    if not ids:
        return
    try:
        r = requests.post("https://api.semanticscholar.org/graph/v1/paper/batch",
                          params={"fields": "venue,citationCount,externalIds"},
                          json={"ids": ids[:500]}, headers=UA, timeout=60)
        r.raise_for_status()
    except requests.RequestException as e:
        print(f"Semantic Scholar enrichment skipped: {e}")
        return
    by_arxiv = {(d.get("externalIds") or {}).get("ArXiv"): d for d in r.json() if d}
    for p in papers:
        d = by_arxiv.get(p.get("arxiv_id"))
        if d:
            if d.get("venue"):
                p["venue"] = f"{p['venue']} {d['venue']}".strip()
            p["citations"] = d.get("citationCount") or 0


def merge(papers):
    """Dedupe by id; ADS wins for venue (it knows the journal), arXiv for the rest."""
    out = {}
    for p in papers:
        q = out.get(p["id"])
        if q is None:
            out[p["id"]] = p
        elif p["source"] == "ads":
            q["venue"] = f"{q['venue']} {p['venue']}".strip()
            q["source"] = "arxiv+ads"
    return list(out.values())
