from typing import List, Dict, Any, Optional
import asyncio
import logging
from app.confluence.client import MultiInstanceConfluenceClient
from app.confluence.cql_builder import AdvancedCQLBuilder
from app.db.models import UserPreference
from app.utils.retry import retry_with_backoff
from sqlalchemy.ext.asyncio import AsyncSession
from app.utils.rate_limit import check_rate_limit
from app.config.settings import settings
import re
from datetime import datetime

logger = logging.getLogger(__name__)

class EnhancedConfluenceSearchService:
    """
    Enhanced search service with advanced CQL capabilities.
    """

    def __init__(self, db: AsyncSession = None):
        self.client_manager = MultiInstanceConfluenceClient()
        self.db = db
        self.cql_builder = AdvancedCQLBuilder()

    @retry_with_backoff(max_retries=5, base_delay=1000)
    async def smart_search(
        self,
        query: str,
        user_id: Optional[int] = None,
        user_preferences: Optional[UserPreference] = None,
        user_tokens: Optional[Dict[str, Any]] = None,
        max_results: int = 10,
        use_query_expansion: bool = False,
        boost_recent: bool = True,
        max_age_days: Optional[int] = 365
    ) -> List[Dict[str, Any]]:
        """
        Smart search with advanced CQL query building.

        Features:
        - Intelligent term extraction
        - Field-specific searching
        - Optional query expansion
        - Result deduplication
        - Multi-instance aggregation
        """

        # Get instances to search
        instances_to_search = await self._get_instances_to_search(
            user_id, user_preferences
        )

        if not instances_to_search:
            return []

        # Optionally expand query
        queries_to_run = [query]
        if use_query_expansion:
            expanded = await self._expand_query(query)
            queries_to_run.extend(expanded)

        # Search each instance with each query
        all_results = []

        for instance_name in instances_to_search:
            # Get spaces for this instance
            spaces = await self._get_spaces_to_search(
                instance_name, user_preferences
            )

            # Get client
            user_token = user_tokens.get(instance_name) if user_tokens else None
            try:
                client = self.client_manager.get_client_for_user(
                    instance_name=instance_name,
                    user_token=user_token
                )
            except Exception as e:
                logger.warning(f"Could not get client for {instance_name}: {e}")
                continue

            # Search with each query variation
            for search_query in queries_to_run:
                # Build optimized CQL
                cql = self.cql_builder.build_query(
                    user_query=search_query,
                    spaces=spaces,
                    boost_recent=boost_recent,
                    max_age_days=max_age_days
                )

                logger.info(f"CQL Query: {cql}")

                # Execute search
                try:
                    # Check rate limit
                    await check_rate_limit(
                        db=self.db,
                        instance_name=instance_name,
                        user_id=user_id,
                        action="search"
                    )

                    # Execute CQL search
                    results = client.cql(
                        cql=cql,
                        limit=max_results,
                        expand="body.storage,version,space"
                    )

                    # Process results
                    for result in results.get('results', []):
                        content = result.get('content', {})
                        all_results.append({
                            'instance': instance_name,
                            'page_id': content.get('id'),
                            'title': content.get('title'),
                            'space_key': content.get('space', {}).get('key'),
                            'space_name': content.get('space', {}).get('name'),
                            'excerpt': result.get('excerpt', ''),
                            'url': self._build_page_url(instance_name, content.get('id')),
                            'content': content.get('body', {}).get('storage', {}).get('value', ''),
                            'last_modified': content.get('version', {}).get('when'),
                            'cql_score': result.get('score', 0),  # CQL relevance score if available
                            'query_used': search_query  # Track which query found this
                        })

                except Exception as e:
                    logger.error(f"Search error for {instance_name}: {e}")
                    continue

        # Deduplicate results (same page found by multiple queries)
        unique_results = self._deduplicate_results(all_results)

        # Sort by relevance
        sorted_results = self._sort_by_relevance(unique_results, query)

        return sorted_results[:max_results]

    def _deduplicate_results(
        self,
        results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Remove duplicate pages, keeping highest scoring version.
        """

        seen_pages = {}

        for result in results:
            page_key = f"{result['instance']}:{result['page_id']}"

            if page_key not in seen_pages:
                seen_pages[page_key] = result
            else:
                # Keep one with higher CQL score
                existing_score = seen_pages[page_key].get('cql_score', 0)
                new_score = result.get('cql_score', 0)

                if new_score > existing_score:
                    seen_pages[page_key] = result

        return list(seen_pages.values())

    def _sort_by_relevance(
        self,
        results: List[Dict[str, Any]],
        original_query: str
    ) -> List[Dict[str, Any]]:
        """
        Sort results by combined relevance score.

        Factors:
        1. CQL score (if available)
        2. Title keyword matches
        3. Recency
        """

        query_keywords = set(
            re.findall(r'\b\w+\b', original_query.lower())
        )

        for result in results:
            # Title match score
            title_words = set(re.findall(r'\b\w+\b', result['title'].lower()))
            title_match = len(query_keywords & title_words) / len(query_keywords) if query_keywords else 0

            # Recency score (0-1, linear decay over 365 days)
            if result.get('last_modified'):
                try:
                    modified = datetime.fromisoformat(result['last_modified'].replace('Z', '+00:00'))
                    age_days = (datetime.now(modified.tzinfo) - modified).days
                    recency = max(0, 1 - (age_days / 365))
                except:
                    recency = 0.5
            else:
                recency = 0.5

            # Combined score
            cql_score = result.get('cql_score', 0.5)

            result['relevance_score'] = (
                cql_score * 0.4 +
                title_match * 0.4 +
                recency * 0.2
            )

        # Sort by relevance
        results.sort(key=lambda x: x['relevance_score'], reverse=True)

        return results

    def _build_page_url(self, instance_name: str, page_id: str) -> str:
        """Build Confluence page URL"""
        from app.config.confluence import load_confluence_instances

        config = load_confluence_instances()[instance_name]
        return f"{config.url}/pages/viewpage.action?pageId={page_id}"

    async def _get_instances_to_search(
        self,
        user_id: Optional[int],
        user_preferences: Optional[UserPreference]
    ) -> List[str]:
        """Determine which instances to search based on preferences"""

        if not user_preferences:
            # No preferences - use default instances
            return settings.DEFAULT_SEARCH_INSTANCES

        # Apply allowlist/blocklist
        all_instances = list(settings.CONFLUENCE_INSTANCES)

        # Apply allowlist (if not empty)
        if user_preferences.allowed_instances:
            all_instances = [
                inst for inst in all_instances
                if inst in user_preferences.allowed_instances
            ]

        # Apply blocklist
        if user_preferences.blocked_instances:
            all_instances = [
                inst for inst in all_instances
                if inst not in user_preferences.blocked_instances
            ]

        return all_instances

    async def _get_spaces_to_search(
        self,
        instance_name: str,
        user_preferences: Optional[UserPreference]
    ) -> Optional[List[str]]:
        """Determine which spaces to search for an instance"""

        if not user_preferences:
            return None  # Search all spaces

        # Check instance-specific preferences
        if user_preferences.allowed_spaces:
            instance_spaces = user_preferences.allowed_spaces.get(instance_name)
            if instance_spaces:
                return instance_spaces
        
        if user_preferences.blocked_spaces:
            instance_blocked = user_preferences.blocked_spaces.get(instance_name)
            if instance_blocked:
                # This is not quite right, if spaces are blocked we should get all spaces and filter
                # For now, returning None will search all spaces
                return None

        return None  # Search all spaces

    async def _expand_query(self, query: str) -> List[str]:
        """
        Expand query with synonyms and related terms.
        Uses LLM for intelligent expansion.
        """
        # This would use the QueryExpander class
        # For now, return original query only
        return [query]
