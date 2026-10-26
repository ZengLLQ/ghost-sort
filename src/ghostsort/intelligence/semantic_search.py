"""Local search and context-aware ranking for GhostSort."""
from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional

from ghostsort.domain.models import FileRecord
from ghostsort.storage.repositories import FileRepository


class SearchEngine:
    """Provides keyword, metadata, full-text, and natural-language query ranking."""

    def __init__(self, file_repo: FileRepository):
        self.file_repo = file_repo

    def search(
        self,
        query: str,
        category: Optional[str] = None,
        limit: int = 50,
        semantic_mode: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Execute search query with relevance ranking.
        Returns list of dicts with file record, score, and explanation.
        """
        if not query.strip():
            records = self.file_repo.list_all(category=category, limit=limit)
            return [{"record": r, "score": 1.0, "match_reason": "Recent file"} for r in records]

        # Extract tokens
        tokens = [t.lower() for t in re.findall(r'\w+', query) if len(t) >= 2]
        if not tokens:
            records = self.file_repo.list_all(category=category, limit=limit)
            return [{"record": r, "score": 1.0, "match_reason": "Recent file"} for r in records]

        # Query FTS or standard repo search
        fts_query = " OR ".join(f'"{t}"' for t in tokens)
        candidates = self.file_repo.search_fts(fts_query, limit=limit * 2)
        if not candidates:
            # Fallback to broad search
            candidates = self.file_repo.list_all(search_query=tokens[0], category=category, limit=limit * 2)

        # Deduplicate candidates by file ID
        seen_ids = set()
        unique_candidates = []
        for rec in candidates:
            if rec.id not in seen_ids:
                seen_ids.add(rec.id)
                unique_candidates.append(rec)

        results = []
        for rec in unique_candidates:
            if category and category != "All" and rec.category != category:
                continue

            score, reasons = self._score_relevance(rec, tokens, query)
            if score > 0:
                results.append({
                    "record": rec,
                    "score": round(score, 3),
                    "match_reason": "; ".join(reasons) if reasons else "Keyword match"
                })

        # Sort descending by score
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:limit]

    def _score_relevance(self, rec: FileRecord, tokens: List[str], full_query: str) -> tuple[float, List[str]]:
        score = 0.0
        reasons = []

        name_lower = rec.name.lower()
        path_lower = rec.path.lower()
        cat_lower = rec.category.lower()
        text_lower = (rec.extracted_text or "").lower()

        # Exact phrase match in filename
        if full_query.lower() in name_lower:
            score += 10.0
            reasons.append("Exact query in filename")

        for token in tokens:
            if token in name_lower:
                score += 3.0
                reasons.append(f"Filename contains '{token}'")
            elif token in cat_lower:
                score += 1.5
                reasons.append(f"Category matches '{token}'")
            elif token in path_lower:
                score += 1.0
                reasons.append(f"Path matches '{token}'")
            elif text_lower and token in text_lower:
                count = text_lower.count(token)
                term_score = min(2.5, 0.5 + math.log1p(count))
                score += term_score
                reasons.append(f"Extracted content matches '{token}' ({count}x)")

        # Recency bonus: files modified within last 30 days get small boost
        return score, list(dict.fromkeys(reasons))
