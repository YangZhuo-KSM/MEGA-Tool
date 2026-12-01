"""Rank main-reading alignment groups by literal German and Chinese phrases."""

from collections import Counter
from math import log1p

from .search import normalize


def retrieve(data, terms, limit=8):
    """Return matching alignment IDs, preserving corpus order for tied scores."""
    if isinstance(terms, str):
        terms = [terms]
    needles = dict.fromkeys(normalize(term.strip())[0] for term in terms if term.strip())
    alignments = data['alignments']
    if not needles or not alignments or limit <= 0:
        return []

    texts = {unit['id']: normalize(unit['text'])[0] for unit in data['units']}
    document_frequency = Counter()
    matches = []
    total_length = 0
    for group in alignments:
        parts = [texts[uid] for uid in group['de_ids'] + group['zh_ids']]
        length = sum(map(len, parts))
        total_length += length
        # Count within each text, so a phrase cannot span units or editions.
        counts = {}
        for term in needles:
            hits = sum(part.count(term) for part in parts)
            if hits:
                counts[term] = hits
        if counts:
            document_frequency.update(counts.keys())
            matches.append((group['id'], length, counts))

    num_groups = len(alignments)
    average_length = total_length / num_groups
    weights = {term: log1p((num_groups - freq + 0.5) / (freq + 0.5))
               for term, freq in document_frequency.items()}
    scores = {}
    for aid, length, counts in matches:
        # BM25 with light length normalization for uneven bilingual paragraphs.
        saturation = 1.2 * (0.75 + 0.25 * length / average_length)
        scores[aid] = sum(weights[term] * hits / (hits + saturation)
                          for term, hits in counts.items())
    return sorted(scores, key=scores.get, reverse=True)[:limit]
