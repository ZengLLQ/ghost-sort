"""Search and query application service."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from ghostsort.domain.models import FileRecord
from ghostsort.intelligence.semantic_search import SearchEngine
from ghostsort.storage.repositories import FileRepository


class SearchService:
    """Provides file search, filtering, and semantic query capabilities."""

    def __init__(self, file_repo: FileRepository):
        self.file_repo = file_repo
        self.search_engine = SearchEngine(file_repo)

    def query(
        self,
        text: str,
        category: Optional[str] = None,
        limit: int = 50,
        semantic_mode: bool = False
    ) -> List[Dict[str, Any]]:
        return self.search_engine.search(
            query=text,
            category=category,
            limit=limit,
            semantic_mode=semantic_mode
        )
