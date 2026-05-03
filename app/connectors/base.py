"""Base connector with caching, deduplication, and conflict resolution."""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime
import hashlib
from fuzzywuzzy import fuzz
from app.core.cache import cache_manager
from app.core.logging import logger
from app.core.config import get_settings

class BaseConnector(ABC):
    """Abstract base class for ERP connectors."""

    def __init__(self, domain: str):
        self.domain = domain
        self.settings = get_settings()
        self.source_priority = {"erp_v1": 1, "legacy_db": 2, "floor_system": 3}

    @abstractmethod
    async def fetch(self, **filters) -> List[Dict[str, Any]]:
        """Fetch data from ERP backend."""
        pass

    @abstractmethod
    def normalize(self, raw_data: List[Dict]) -> List[Any]:
        """Normalize raw data to canonical model."""
        pass

    async def get(self, use_cache: bool = True, **filters) -> List[Any]:
        """Get data with caching and deduplication."""
        cache_key = self._generate_cache_key(filters)

        if use_cache:
            cached = await cache_manager.get(cache_key)
            if cached:
                logger.debug(f"Cache hit for {self.domain}: {cache_key}")
                return cached

        raw_data = await self.fetch(**filters)
        normalized = self.normalize(raw_data)
        deduplicated = self._deduplicate(normalized)
        resolved = self._resolve_conflicts(deduplicated)

        if use_cache:
            await cache_manager.set(cache_key, resolved)

        return resolved

    def _generate_cache_key(self, filters: Dict) -> str:
        """Generate deterministic cache key."""
        filter_str = str(sorted(filters.items()))
        hash_val = hashlib.md5(filter_str.encode()).hexdigest()[:12]
        return f"{self.domain}:{hash_val}"

    def _deduplicate(self, records: List[Any]) -> List[Any]:
        """Remove duplicate records using deterministic rules."""
        seen = {}
        duplicates_found = 0

        for record in records:
            key = self._get_record_key(record)
            if key in seen:
                duplicates_found += 1
                # Keep most recent
                if getattr(record, 'last_updated', datetime.min) > getattr(seen[key], 'last_updated', datetime.min):
                    seen[key] = record
            else:
                seen[key] = record

        if duplicates_found > 0:
            logger.info(f"Consolidated {duplicates_found} duplicate records in {self.domain}")

        return list(seen.values())

    def _get_record_key(self, record: Any) -> str:
        """Extract unique key from record."""
        if hasattr(record, 'sale_id'):
            return record.sale_id
        elif hasattr(record, 'sku'):
            return f"{record.sku}:{getattr(record, 'warehouse_id', 'default')}"
        elif hasattr(record, 'task_id'):
            return record.task_id
        elif hasattr(record, 'commission_id'):
            return record.commission_id
        return str(hash(record))

    def _resolve_conflicts(self, records: List[Any]) -> List[Any]:
        """Resolve conflicts between multiple sources."""
        resolved = []

        for record in records:
            if hasattr(record, 'source_system') and record.source_system:
                priority = self.source_priority.get(record.source_system, 99)
                # In real implementation, would compare with existing and flag conflicts
                record._conflict_flags = []
            resolved.append(record)

        return resolved

    def fuzzy_match(self, query: str, choices: List[str], threshold: float = 0.8) -> Optional[str]:
        """Fuzzy match query against choices."""
        best_match = None
        best_score = 0

        for choice in choices:
            score = fuzz.ratio(query.lower(), choice.lower()) / 100.0
            if score > best_score and score >= threshold:
                best_score = score
                best_match = choice

        return best_match
