# app/retrieval.py
# Poor man's RAG: term-overlap scoring instead of an embeddings API. It's not
# fancy, it's not going to win a benchmark, but it's free and it works well
# enough on a single-project document set that fits in RAM.

import re
from collections import Counter

STOPWORDS = set("""
a an the of to in on for and or is are was were be been being this that these those
with as by at from into over under about what which who whom does do did shall must
required requirement responsible provide furnish install our we you your
""".split())


def _tokenize(text: str):
    return [w for w in re.findall(r"[a-zA-Z][a-zA-Z0-9\-]{2,}", text.lower()) if w not in STOPWORDS]


def score_chunks(question: str, chunks: list, top_n: int = 8):
    """chunks: list of objects with .text, .page_number, .document (for filename).
    Returns top_n chunks ranked by simple token overlap with the question."""
    q_terms = Counter(_tokenize(question))
    if not q_terms:
        return chunks[:top_n]

    scored = []
    for c in chunks:
        c_terms = Counter(_tokenize(c.text))
        overlap = sum(min(q_terms[t], c_terms[t]) for t in q_terms)
        if overlap > 0:
            scored.append((overlap, c))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [c for _, c in scored[:top_n]]


def score_findings(question: str, findings: list, top_n: int = 15):
    q_terms = Counter(_tokenize(question))
    scored = []
    for f in findings:
        blob = f"{f.title} {f.description} {f.category} {f.responsible_party}"
        f_terms = Counter(_tokenize(blob))
        overlap = sum(min(q_terms[t], f_terms[t]) for t in q_terms)
        if overlap > 0:
            scored.append((overlap, f))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [f for _, f in scored[:top_n]]
