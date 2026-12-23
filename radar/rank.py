"""Embedding-based scoring: topics + decayed likes - dislikes + venue tier."""
import datetime as dt
import re

import numpy as np


class Embedder:
    def __init__(self, model_name):
        import torch
        from transformers import AutoModel, AutoTokenizer
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModel.from_pretrained(model_name).eval()

    def __call__(self, texts, batch=32):
        vecs = []
        with self.torch.no_grad():
            for i in range(0, len(texts), batch):
                enc = self.tok(texts[i:i + batch], padding=True, truncation=True,
                               max_length=512, return_tensors="pt")
                cls = self.model(**enc).last_hidden_state[:, 0]  # SPECTER uses [CLS]
                vecs.append(cls.numpy())
        v = np.concatenate(vecs) if vecs else np.zeros((0, 768))
        return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)


def paper_text(p, sep):
    return f"{p['title']}{sep}{p.get('abstract', '')}"


def _z(x):
    return (x - x.mean()) / (x.std() + 1e-9) if len(x) else x


def venue_tier(venue, tiers):
    best = 0.0
    for tier, names in tiers.items():
        for n in names:
            if re.search(rf"(?<![A-Za-z]){re.escape(n)}(?![A-Za-z])", venue or "", re.I):
                best = max(best, float(tier))
    return best


def score(papers, topics, likes, dislikes, cfg, today):
    """Adds `score` and `why` (component breakdown) to each paper in place.

    likes / dislikes: dicts with title, abstract, date (ISO) and optional weight.
    """
    emb = Embedder(cfg["embedding_model"])
    sep = emb.tok.sep_token
    P = emb([paper_text(p, sep) for p in papers])
    T = emb([f"{n}{sep}{t}" for n, t in topics])
    S = P @ T.T                                       # papers x topics
    rows = np.arange(len(papers))
    if cfg.get("group_by_topic") and len(papers) >= 8:
        # Z-score each topic's column, so a paper goes to the topic it stands out
        # in. Raw similarity favours broadly worded topics and starves narrow ones.
        Zt = (S - S.mean(axis=0)) / (S.std(axis=0) + 1e-9)
        best_topic = Zt.argmax(axis=1)
        topic_part = Zt[rows, best_topic]
    else:
        best_topic = S.argmax(axis=1)
        topic_part = _z(S.max(axis=1))
    topic_sim = S[rows, best_topic]

    def decayed(rows):
        if not rows:
            return None, None
        V = emb([paper_text(r, sep) for r in rows])
        age = np.array([(today - dt.date.fromisoformat(r["date"])).days for r in rows])
        w = 0.5 ** (age / cfg["like_half_life_days"]) * np.array([r.get("weight", 1.0) for r in rows])
        return V, w

    L, lw = decayed(likes)
    if L is not None:
        S = P @ L.T                                   # papers x likes
        k = min(3, S.shape[1])
        top = np.argsort(-S, axis=1)[:, :k]           # 3 nearest likes per paper
        s, w = np.take_along_axis(S, top, 1), lw[top]
        liked_sim = (s * w).sum(1) / (w.sum(1) + 1e-9)
    else:
        liked_sim = np.zeros(len(papers))

    D, _ = decayed(dislikes)
    disliked_sim = (P @ D.T).max(axis=1) if D is not None else np.zeros(len(papers))

    W = cfg["weights"]
    venue = np.array([venue_tier(p.get("venue", ""), cfg["venue_tiers"]) for p in papers])
    total = (W["topic"] * topic_part + W["liked"] * _z(liked_sim)
             - (W["disliked"] * _z(disliked_sim) if D is not None else 0)
             + W["venue"] * venue)
    for i, p in enumerate(papers):
        p["score"] = round(float(total[i]), 3)
        p["why"] = {"topic": topics[best_topic[i]][0],
                    "topic_sim": round(float(topic_sim[i]), 3),
                    "liked_sim": round(float(liked_sim[i]), 3),
                    "disliked_sim": round(float(disliked_sim[i]), 3),
                    "venue_tier": venue[i]}
    papers.sort(key=lambda p: -p["score"])
    return papers


def top_per_topic(papers, topic_names, k):
    """The k best-scoring papers of each topic, in topic order. `papers` must
    already be scored (sorted by score, each with why.topic)."""
    out = []
    for name in topic_names:
        out += [p for p in papers if p["why"]["topic"] == name][:k]
    return out
