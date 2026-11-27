"""Query intent detection and entity extraction."""
import re
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from difflib import SequenceMatcher
try:
    from fuzzywuzzy import fuzz
except ImportError:
    class FuzzFallback:
        @staticmethod
        def ratio(s1, s2):
            return int(SequenceMatcher(None, s1, s2).ratio() * 100)
        @staticmethod
        def partial_ratio(s1, s2):
            return int(SequenceMatcher(None, s1, s2).ratio() * 100)
    fuzz = FuzzFallback()
from app.core.logging import logger
from app.models.mock_data import PRODUCTS

class QueryAnalyzer:
    """Analyzes natural language queries for intent and entities."""

    def __init__(self):
        self.intent_patterns = {
            "sales_query": ["sales", "revenue", "sold", "selling", "sell", "top selling", "best performing", "orders", "order", "product", "products", "units sold"],
            "inventory_query": ["stock", "inventory", "warehouse", "quantity", "reorder", "low stock", "in stock", "items", "warehouses"],
            "task_query": ["task", "tasks", "assignment", "assignments", "employee", "completed", "pending", "reassigned", "completion rate"],
            "forecast_query": ["forecast", "predict", "prediction", "demand", "projection", "next week", "upcoming"],
            "commission_query": ["commission", "commissions", "payout", "rep performance", "sales rep", "bonus", "anomalies", "anomaly", "payouts"]
        }

    def analyze(self, query: str) -> Dict[str, Any]:
        """Analyze query and extract intent, entities, and time ranges."""
        query_lower = query.lower()

        # Detect intent
        intent = self._detect_intent(query_lower)

        # Extract entities
        entities = {
            "skus": self._extract_skus(query),
            "regions": self._extract_regions(query_lower),
            "employees": self._extract_employees(query),
            "time_range": self._extract_time_range(query_lower),
            "warehouses": self._extract_warehouses(query_lower)
        }

        # Resolve ambiguous product names
        resolved_skus = self._resolve_products(query_lower, entities["skus"])
        entities["resolved_skus"] = resolved_skus

        # Detect if forecasting is requested
        is_forecast = intent == "forecast_query" or any(word in query_lower for word in ["forecast", "predict", "will"])

        return {
            "intent": intent,
            "entities": entities,
            "is_forecast": is_forecast,
            "original_query": query,
            "confidence": self._calculate_confidence(intent, entities)
        }

    def _detect_intent(self, query: str) -> str:
        """Detect query intent based on keyword and regex matching."""
        # Check high-confidence regex patterns first
        if re.search(r'\btop\s+(\d+\s+)?selling\b|\btop\s+(\d+\s+)?products?\b|\bproduct\s+sales\b', query):
            return "sales_query"
        if re.search(r'\b(forecast|predict(ion)?|demand\s+projection)\b', query):
            return "forecast_query"
        if re.search(r'\b(commission\s+anomal(y|ies)|rep\s+performance|sales\s+bonus)\b', query):
            return "commission_query"
        if re.search(r'\b(task\s+completion|reassigned\s+tasks?|task\s+stats)\b', query):
            return "task_query"
        if re.search(r'\b(low\s+stock|out\s+of\s+stock|stock\s+level|reorder\s+point)\b', query):
            return "inventory_query"

        scores = {}
        for intent, keywords in self.intent_patterns.items():
            score = sum(1 for kw in keywords if kw in query)
            scores[intent] = score

        if max(scores.values()) > 0:
            return max(scores, key=scores.get)
        return "general_query"

    def _extract_skus(self, query: str) -> List[str]:
        """Extract SKU references from query."""
        sku_pattern = r'SKU-\d+'
        return re.findall(sku_pattern, query, re.IGNORECASE)

    def _extract_regions(self, query: str) -> List[str]:
        """Extract region references."""
        regions = ["northeast", "southeast", "midwest", "west", "southwest"]
        found = [r.title() for r in regions if r in query]
        return found

    def _extract_employees(self, query: str) -> List[str]:
        """Extract employee IDs."""
        emp_pattern = r'EMP-\d+'
        return re.findall(emp_pattern, query, re.IGNORECASE)

    def _extract_warehouses(self, query: str) -> List[str]:
        """Extract warehouse IDs."""
        wh_pattern = r'WH-[A-Z]'
        return re.findall(wh_pattern, query, re.IGNORECASE)

    def _extract_time_range(self, query: str) -> Dict[str, Any]:
        """Extract and normalize time ranges."""
        now = datetime.now()
        result = {"start": None, "end": now, "description": "all time", "is_default": True}

        # Check for specific time references
        if "last month" in query or "previous month" in query:
            first_day = now.replace(day=1)
            last_month_end = first_day - timedelta(days=1)
            last_month_start = last_month_end.replace(day=1)
            result = {
                "start": last_month_start,
                "end": last_month_end,
                "description": "last month",
                "is_default": False
            }
        elif "last week" in query:
            week_end = now - timedelta(days=now.weekday() + 1)
            week_start = week_end - timedelta(days=6)
            result = {
                "start": week_start,
                "end": week_end,
                "description": "last week",
                "is_default": False
            }
        elif "yesterday" in query:
            yesterday = now - timedelta(days=1)
            result = {
                "start": yesterday.replace(hour=0, minute=0, second=0),
                "end": yesterday.replace(hour=23, minute=59, second=59),
                "description": "yesterday",
                "is_default": False
            }
        elif "today" in query:
            result = {
                "start": now.replace(hour=0, minute=0, second=0),
                "end": now,
                "description": "today",
                "is_default": False
            }
        elif "recently" in query or "lately" in query:
            result = {
                "start": now - timedelta(days=7),
                "end": now,
                "description": "last 7 days",
                "is_default": False
            }
        elif re.search(r'last (\d+) days', query):
            match = re.search(r'last (\d+) days', query)
            days = int(match.group(1))
            result = {
                "start": now - timedelta(days=days),
                "end": now,
                "description": f"last {days} days",
                "is_default": False
            }
        elif re.search(r'q[1-4]', query):
            match = re.search(r'q([1-4])', query)
            quarter = int(match.group(1))
            result = {
                "start": datetime(now.year, (quarter-1)*3 + 1, 1),
                "end": datetime(now.year, quarter*3 + 1, 1) - timedelta(days=1),
                "description": f"Q{quarter} {now.year}",
                "is_default": False
            }

        return result

    def _resolve_products(self, query: str, extracted_skus: List[str]) -> Dict[str, Any]:
        """Resolve ambiguous product names to SKUs."""
        if extracted_skus:
            return {"found": extracted_skus, "ambiguous": False}

        # Try fuzzy matching product names
        product_names = {info["name"].lower(): sku for sku, info in PRODUCTS.items()}

        best_match = None
        best_score = 0
        for name, sku in product_names.items():
            score = fuzz.partial_ratio(query.lower(), name)
            if score > best_score and score >= 70:
                best_score = score
                best_match = sku

        if best_match:
            return {"found": [best_match], "ambiguous": False, "matched_name": PRODUCTS[best_match]["name"]}

        # Check for vague references
        vague_terms = ["widget", "gadget", "tool", "component"]
        for term in vague_terms:
            if term in query.lower():
                matching = [sku for sku, info in PRODUCTS.items() if term.lower() in info["name"].lower()]
                if len(matching) > 1:
                    return {
                        "found": [],
                        "ambiguous": True,
                        "suggestions": [{"sku": sku, "name": PRODUCTS[sku]["name"]} for sku in matching[:3]]
                    }
                elif matching:
                    return {"found": matching, "ambiguous": False}

        return {"found": [], "ambiguous": False}

    def _calculate_confidence(self, intent: str, entities: Dict) -> str:
        """Calculate query parsing confidence."""
        if intent == "general_query":
            return "low"
        if entities["resolved_skus"].get("ambiguous"):
            return "partial"
        if not entities["time_range"]["is_default"] or entities["skus"] or entities["regions"]:
            return "high"
        return "partial"
