"""Tiny BM25 implementation, built per query over the already-permitted chunks only."""

import math
import re
from collections import Counter

TOKEN = re.compile(r"[a-z0-9]+")
STOPWORDS = frozenset(
    "a an the of to in on for and or is are was were be do does did how what when who which "
    "i my me we our you your it its at by with from that this can must should many much".split()
)


def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN.findall(text.lower()) if t not in STOPWORDS]


def bm25_scores(query: str, documents: list[str], k1: float = 1.5, b: float = 0.75) -> list[float]:
    docs = [tokenize(d) for d in documents]
    if not docs:
        return []
    avg_len = sum(len(d) for d in docs) / len(docs) or 1.0
    df: Counter = Counter()
    for d in docs:
        df.update(set(d))
    n = len(docs)
    q_terms = tokenize(query)
    scores = []
    for d in docs:
        tf = Counter(d)
        score = 0.0
        for term in q_terms:
            if term not in tf:
                continue
            idf = math.log(1 + (n - df[term] + 0.5) / (df[term] + 0.5))
            freq = tf[term]
            score += idf * freq * (k1 + 1) / (freq + k1 * (1 - b + b * len(d) / avg_len))
        scores.append(score)
    return scores
