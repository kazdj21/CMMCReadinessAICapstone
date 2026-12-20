"""Transparent lexical ranking of assessment objectives for evidence narratives."""
from __future__ import annotations

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from core.validation import ValidationError, required_text


def rank_objectives(narrative: str, corpus, limit: int = 10) -> list[dict]:
    """Return lexical objective matches; return no candidates when there is no text overlap."""
    narrative = required_text(narrative, "narrative")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 320:
        raise ValidationError("limit must be between 1 and 320")
    objectives = corpus.tables["assessment_objectives"]
    documents = []
    for objective in objectives:
        requirement = corpus.requirements[objective["requirement_id"]]
        documents.append(" ".join((requirement["title"], requirement["requirement_text"], objective["objective_text"])))
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
    matrix = vectorizer.fit_transform([narrative, *documents])
    scores = cosine_similarity(matrix[0:1], matrix[1:]).ravel()
    ranked = sorted(((row, score) for row, score in zip(objectives, scores) if score > 0),
                    key=lambda item: (-float(item[1]), item[0]["objective_id"]))[:limit]
    return [{"objective_id": row["objective_id"], "requirement_id": row["requirement_id"],
             "family": row["domain"], "objective_text": row["objective_text"],
             "similarity": round(float(score), 4)} for row, score in ranked]
