from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from enum import Enum
import re
from dataclasses import dataclass

class SearchField(str, Enum):
    """Available CQL search fields"""
    TEXT = "text"
    TITLE = "title"
    SPACE = "space"
    TYPE = "type"
    CREATED = "created"
    LAST_MODIFIED = "lastModified"
    CREATOR = "creator"
    CONTRIBUTOR = "contributor"
    LABEL = "label"
    ANCESTOR = "ancestor"

class SearchOperator(str, Enum):
    """CQL operators"""
    EQUALS = "="
    NOT_EQUALS = "!="
    CONTAINS = "~"
    NOT_CONTAINS = "!~"
    IN = "IN"
    NOT_IN = "NOT IN""
    GREATER_THAN = ">"
    LESS_THAN = "<"

@dataclass
class QueryTerm:
    """Represents a single search term with metadata"""
    term: str
    importance: float  # 0.0 to 1.0
    field_preference: List[SearchField]  # Preferred fields to search
    is_phrase: bool = False  # Whether to search as exact phrase
    is_required: bool = True  # Whether this term must appear

@dataclass
class CQLFilter:
    """Represents a filter condition"""
    field: SearchField
    operator: SearchOperator
    value: Any

class AdvancedCQLBuilder:
    """
    Build optimized CQL queries with intelligent term handling.
    
    Key Optimizations:
    1. Field-specific searches (title vs text)
    2. Phrase detection and handling
    3. Boolean logic optimization
    4. Relevance boosting through query structure
    5. Type and date filtering
    """
    
    def __init__(self):
        # Common stop words to filter out
        self.stop_words = {
            'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'for',
            'from', 'has', 'he', 'in', 'is', 'it', 'its', 'of', 'on',
            'that', 'the', 'to', 'was', 'will', 'with', 'how', 'what',
            'when', 'where', 'who', 'why', 'can', 'could', 'should'
        }
        
        # Technical keywords that should always be preserved
        self.technical_keywords = {
            'api', 'rest', 'http', 'https', 'ssl', 'tls', 'oauth',
            'jwt', 'json', 'xml', 'yaml', 'sql', 'nosql', 'docker',
            'kubernetes', 'aws', 'gcp', 'azure', 'ci', 'cd', 'git'
        }
        
        # Question words that indicate intent
        self.question_words = {
            'how', 'what', 'when', 'where', 'why', 'who', 'which'
        }
    
    def build_query(
        self,
        user_query: str,
        spaces: Optional[List[str]] = None,
        filters: Optional[List[CQLFilter]] = None,
        date_range: Optional[Dict[str, datetime]] = None,
        boost_recent: bool = True,
        max_age_days: Optional[int] = None
    ) -> str:
        """
        Build an optimized CQL query from user input.
        
        Args:
            user_query: Natural language query from user
            spaces: List of space keys to search
            filters: Additional filter conditions
            date_range: Optional date range for results
            boost_recent: Whether to prioritize recent content
            max_age_days: Maximum age of content in days
        
        Returns:
            Optimized CQL query string
        """
        
        # Step 1: Analyze query and extract terms
        query_terms = self._analyze_query(user_query)
        
        # Step 2: Build core search expression
        search_expression = self._build_search_expression(query_terms)
        
        # Step 3: Add filters
        filter_expressions = []
        
        # Space filter
        if spaces:
            filter_expressions.append(self._build_space_filter(spaces))
        
        # Type filter (always exclude non-pages)
        filter_expressions.append('type = page')
        
        # Date filters
        if date_range:
            filter_expressions.append(
                self._build_date_filter(date_range)
            )
        elif max_age_days:
            cutoff = datetime.now() - timedelta(days=max_age_days)
            filter_expressions.append(
                f'lastModified >= "{cutoff.strftime("%Y-%m-%d")}"'
            )
        
        # Custom filters
        if filters:
            for filter_item in filters:
                filter_expressions.append(
                    self._build_filter_expression(filter_item)
                )
        
        # Step 4: Combine all parts
        query_parts = [search_expression] + filter_expressions
        final_query = " AND ".join(f"({part})" for part in query_parts if part)
        
        return final_query
    
    def _analyze_query(self, query: str) -> List[QueryTerm]:
        """
        Analyze user query and extract meaningful terms with metadata.
        
        This is the intelligence layer that determines:
        - Which terms are important
        - Where to search for each term
        - Whether terms should be treated as phrases
        """
        
        # Detect quoted phrases
        phrases = re.findall(r'"([^"]+)"', query)
        
        # Remove phrases from query to process remaining terms
        query_without_phrases = re.sub(r'"[^"]+"', '', query)
        
        # Extract individual terms
        raw_terms = re.findall(r'\b\w+\b', query_without_phrases.lower())
        
        query_terms = []
        
        # Process phrases first (highest importance)
        for phrase in phrases:
            query_terms.append(QueryTerm(
                term=phrase,
                importance=1.0,
                field_preference=[SearchField.TITLE, SearchField.TEXT],
                is_phrase=True,
                is_required=True
            ))
        
        # Categorize remaining terms
        important_terms = []
        optional_terms = []
        
        for term in raw_terms:
            # Skip very short terms
            if len(term) <= 2:
                continue
            
            # Technical keywords are always important
            if term in self.technical_keywords:
                important_terms.append(term)
                continue
            
            # Skip stop words unless they're question words
            if term in self.stop_words:
                if term in self.question_words:
                    # Question words indicate search intent, keep but mark optional
                    optional_terms.append(term)
                continue
            
            # Check if term looks like:
            # - Acronym (all caps): Important
            # - Version number: Important
            # - Camel case: Important (likely product/feature name)
            if self._is_likely_important(term):
                important_terms.append(term)
            else:
                optional_terms.append(term)
        
        # Convert to QueryTerm objects
        for term in important_terms:
            # Important terms should appear in title OR text
            query_terms.append(QueryTerm(
                term=term,
                importance=0.9,
                field_preference=[SearchField.TITLE, SearchField.TEXT],
                is_phrase=False,
                is_required=True
            ))
        
        for term in optional_terms:
            # Optional terms boost relevance but aren't required
            query_terms.append(QueryTerm(
                term=term,
                importance=0.5,
                field_preference=[SearchField.TEXT],
                is_phrase=False,
                is_required=False
            ))
        
        return query_terms
    
    def _build_search_expression(self, query_terms: List[QueryTerm]) -> str:
        """
        Build the core search expression with optimized boolean logic.
        
        Strategy:
        1. Group terms by field preference
        2. Use OR within field groups for flexibility
        3. Use AND between required terms
        4. Add optional terms with OR to boost relevance
        """
        
        if not query_terms:
            return ""
        
        required_terms = [t for t in query_terms if t.is_required]
        optional_terms = [t for t in query_terms if not t.is_required]
        
        expressions = []
        
        # Process required terms
        if required_terms:
            # Strategy: Each required term must appear in title OR text
            for term in required_terms:
                if term.is_phrase:
                    # Phrase search
                    title_search = f'title ~ "{term.term}"'
                    text_search = f'text ~ "{term.term}"'
                else:
                    # Word search - use wildcards for partial matches
                    # This helps with plurals, tenses, etc.
                    title_search = f'title ~ "{term.term}*"'
                    text_search = f'text ~ "{term.term}*"'
                
                # Must appear in title OR text
                expressions.append(f'({title_search} OR {text_search})')
            
            # Combine required expressions with AND
            required_expression = " AND ".join(expressions)
        else:
            required_expression = ""
        
        # Process optional terms (boost relevance)
        if optional_terms:
            optional_expressions = []
            for term in optional_terms:
                optional_expressions.append(f'text ~ "{term.term}*"')
            
            # Combine optional terms with OR
            optional_expression = " OR ".join(optional_expressions)
            
            # Add to query
            if required_expression:
                # Required AND (any optional)
                final_expression = f'{required_expression} AND ({optional_expression})'
            else:
                # Only optional terms
                final_expression = optional_expression
        else:
            final_expression = required_expression
        
        return final_expression
    
    def _build_space_filter(self, spaces: List[str]) -> str:
        """Build space filter expression"""
        if len(spaces) == 1:
            return f'space = "{spaces[0]}"'
        else:
            space_conditions = [f'space = "{space}"' for space in spaces]
            return " OR ".join(space_conditions)
    
    def _build_date_filter(self, date_range: Dict[str, datetime]) -> str:
        """Build date range filter"""
        conditions = []
        
        if 'start' in date_range:
            start_str = date_range['start'].strftime('%Y-%m-%d')
            conditions.append(f'lastModified >= "{start_str}"')
        
        if 'end' in date_range:
            end_str = date_range['end'].strftime('%Y-%m-%d')
            conditions.append(f'lastModified <= "{end_str}"')
        
        return " AND ".join(conditions)
    
    def _build_filter_expression(self, filter_item: CQLFilter) -> str:
        """Build a single filter expression"""
        field = filter_item.field.value
        op = filter_item.operator.value
        value = filter_item.value
        
        # Format value based on type
        if isinstance(value, str):
            formatted_value = f'"{value}"'
        elif isinstance(value, (list, tuple)):
            formatted_value = f'({",".join(f\'"{v}\