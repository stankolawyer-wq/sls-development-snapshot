from __future__ import annotations

import math
import re
from collections import Counter
from typing import Iterable


TOKEN_RE = re.compile(r"[A-Za-zА-Яа-яІіЇїЄєҐґ0-9]{2,}")


def tokenize(text: str) -> list[str]:
    return [item.lower() for item in TOKEN_RE.findall(text or "")]


def lexical_score(query: str, text: str) -> float:
    q = Counter(tokenize(query))
    d = Counter(tokenize(text))
    if not q or not d:
        return 0.0
    dot = sum(q[token] * d.get(token, 0) for token in q)
    qn = math.sqrt(sum(value * value for value in q.values()))
    dn = math.sqrt(sum(value * value for value in d.values()))
    return dot / (qn * dn) if qn and dn else 0.0


def retrieve_chunks(query: str, queryset, limit: int = 8):
    scored = []
    for chunk in queryset:
        score = lexical_score(
            query,
            f"{chunk.title}\n{chunk.content}",
        )
        if score > 0:
            scored.append((score, chunk))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [
        {
            "id": str(chunk.pk),
            "title": chunk.title,
            "content": chunk.content,
            "source_type": chunk.source_type,
            "source_reference": chunk.source_reference,
            "score": round(score, 4),
        }
        for score, chunk in scored[:limit]
    ]
