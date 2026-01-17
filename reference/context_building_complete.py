# backend/rag/context_builder.py
"""
Advanced Context Building for Keyword-Based RAG

Challenges in context building:
1. LLM context window limits (typically 8k-128k tokens)
2. Confluence pages can be very long (10k+ words)
3. Not all content in a page is relevant to the query
4. Need to maintain source attribution for citations
5. Balance between precision (exact matches) and recall (broader context)

Solutions:
1. Intelligent passage extraction based on keyword proximity
2. Multi-level scoring (keyword density, position, freshness)
3. Sliding window approach with overlap
4. Token budget management
5. Source tracking and citation support
"""

from typing import List, Dict, Any, Tuple, Optional
import re
from bs4 import BeautifulSoup
from dataclasses import dataclass
from collections import defaultdict
import numpy as np

@dataclass
class Passage:
    """Represents an extracted passage from a document"""
    text: str
    score: float
    page_id: str
    title: str
    url: str
    instance: str
    space: str
    start_position: int  # Character position in original document
    end_position: int
    keyword_matches: List[str]
    snippet: str  # Short excerpt for preview

@dataclass
class ContextMetadata:
    """Metadata about the built context"""
    total_tokens: int
    sources_used: int
    passages_extracted: int
    coverage_score: float  # How well query keywords are covered
    avg_passage_score: float

class AdvancedContextBuilder:
    """
    Build optimal context from search results using multiple strategies.
    
    Key Features:
    1. Passage extraction with keyword proximity
    2. Token budget management
    3. Redundancy reduction
    4. Source diversity (don't over-rely on one page)
    5. Quality scoring
    """
    
    def __init__(
        self,
        max_context_tokens: int = 8000,
        min_passage_words: int = 100,
        max_passage_words: int = 500,
        passage_overlap_words: int = 50,
        max_passages_per_page: int = 3,
        diversity_threshold: float = 0.3  # Max % of context from one source
    ):
        self.max_context_tokens = max_context_tokens
        self.min_passage_words = min_passage_words
        self.max_passage_words = max_passage_words
        self.passage_overlap = passage_overlap_words
        self.max_passages_per_page = max_passages_per_page
        self.diversity_threshold = diversity_threshold
    
    def build_context(
        self,
        query: str,
        search_results: List[Dict[str, Any]],
        strategy: str = "balanced"  # "balanced", "precision", "recall"
    ) -> Tuple[str, List[Dict], ContextMetadata]:
        """
        Build optimized context from search results.
        
        Args:
            query: User's query
            search_results: Results from Confluence search
            strategy: Context building strategy
                - "balanced": Balance precision and recall
                - "precision": Favor exact keyword matches, shorter context
                - "recall": Include more context, broader matches
        
        Returns:
            (context_string, sources_list, metadata)
        """
        
        # Extract keywords from query
        keywords = self._extract_keywords(query)
        
        # Extract passages from all results
        all_passages = []
        
        for result in search_results:
            # Clean HTML content
            clean_text = self._clean_html(result.get('content', ''))
            
            # Extract relevant passages
            passages = self._extract_passages(
                text=clean_text,
                keywords=keywords,
                page_id=result['page_id'],
                title=result['title'],
                url=result['url'],
                instance=result['instance'],
                space=result['space_name'],
                strategy=strategy
            )
            
            # Limit passages per page
            all_passages.extend(passages[:self.max_passages_per_page])
        
        # Score and rank passages
        scored_passages = self._score_passages(all_passages, keywords, strategy)
        
        # Select best passages within token budget
        selected_passages = self._select_passages_with_budget(
            scored_passages,
            self.max_context_tokens,
            self.diversity_threshold
        )
        
        # Build final context
        context_string = self._format_context(selected_passages)
        
        # Build sources list
        sources = self._build_sources_list(selected_passages)
        
        # Calculate metadata
        metadata = self._calculate_metadata(
            selected_passages,
            keywords,
            context_string
        )
        
        return context_string, sources, metadata
    
    def _extract_keywords(self, query: str) -> List[str]:
        """
        Extract meaningful keywords from query.
        Same as CQL builder but returns list.
        """
        stop_words = {
            'what', 'how', 'when', 'where', 'why', 'who', 'which',
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at',
            'to', 'for', 'of', 'with', 'by', 'from', 'is', 'are',
            'was', 'were', 'be', 'been', 'being', 'have', 'has',
            'had', 'do', 'does', 'did', 'can', 'could', 'should',
            'would', 'may', 'might', 'must', 'shall', 'will'
        }
        
        # Extract words
        words = re.findall(r'\b\w+\b', query.lower())
        
        # Filter stop words and short words
        keywords = [
            w for w in words 
            if w not in stop_words and len(w) > 2
        ]
        
        return keywords
    
    def _clean_html(self, html_content: str) -> str:
        """Remove HTML tags and extract clean text"""
        
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Remove unwanted elements
        for element in soup(['script', 'style', 'nav', 'footer', 'header']):
            element.decompose()
        
        # Extract text
        text = soup.get_text(separator=' ')
        
        # Clean whitespace
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()
        
        return text
    
    def _extract_passages(
        self,
        text: str,
        keywords: List[str],
        page_id: str,
        title: str,
        url: str,
        instance: str,
        space: str,
        strategy: str
    ) -> List[Passage]:
        """
        Extract relevant passages from document text.
        
        Uses sliding window approach:
        1. Split text into sentences
        2. Create windows of N words
        3. Score each window by keyword relevance
        4. Extract top-scoring windows
        """
        
        # Split into sentences
        sentences = self._split_sentences(text)
        
        if not sentences:
            return []
        
        # Create sliding windows
        windows = []
        current_window = []
        current_words = 0
        current_start_pos = 0
        
        for i, sentence in enumerate(sentences):
            sentence_words = sentence.split()
            word_count = len(sentence_words)
            
            # Calculate position in original text
            if i == 0:
                sentence_start = 0
            else:
                sentence_start = text.find(sentence, current_start_pos)
            
            # Check if window is full
            if current_words + word_count > self.max_passage_words:
                if current_window:
                    # Save current window
                    window_text = ' '.join(current_window)
                    window_start = current_start_pos
                    window_end = sentence_start - 1
                    
                    # Score this window
                    score, matches = self._score_window(
                        window_text,
                        keywords,
                        strategy
                    )
                    
                    # Create snippet (first 150 chars)
                    snippet = window_text[:150] + "..." if len(window_text) > 150 else window_text
                    
                    windows.append({
                        'text': window_text,
                        'score': score,
                        'matches': matches,
                        'start_pos': window_start,
                        'end_pos': window_end,
                        'snippet': snippet
                    })
                
                # Start new window with overlap
                # Keep last N words for continuity
                overlap_sentences = self._get_overlap_sentences(
                    current_window,
                    self.passage_overlap
                )
                
                current_window = overlap_sentences + [sentence]
                current_words = sum(len(s.split()) for s in current_window)
                current_start_pos = sentence_start
            else:
                current_window.append(sentence)
                current_words += word_count
                if not current_window or len(current_window) == 1:
                    current_start_pos = sentence_start
        
        # Add final window
        if current_window:
            window_text = ' '.join(current_window)
            score, matches = self._score_window(window_text, keywords, strategy)
            snippet = window_text[:150] + "..." if len(window_text) > 150 else window_text
            
            windows.append({
                'text': window_text,
                'score': score,
                'matches': matches,
                'start_pos': current_start_pos,
                'end_pos': len(text),
                'snippet': snippet
            })
        
        # Convert to Passage objects
        passages = []
        for window in windows:
            # Skip windows that are too short
            if len(window['text'].split()) < self.min_passage_words:
                continue
            
            passages.append(Passage(
                text=window['text'],
                score=window['score'],
                page_id=page_id,
                title=title,
                url=url,
                instance=instance,
                space=space,
                start_position=window['start_pos'],
                end_position=window['end_pos'],
                keyword_matches=window['matches'],
                snippet=window['snippet']
            ))
        
        return passages
    
    def _score_window(
        self,
        text: str,
        keywords: List[str],
        strategy: str
    ) -> Tuple[float, List[str]]:
        """
        Score a text window by keyword relevance.
        
        Scoring components:
        1. Keyword coverage (% of query keywords present)
        2. Keyword density (frequency relative to text length)
        3. Keyword proximity (how close keywords are to each other)
        4. Position bias (earlier content often more relevant)
        
        Returns:
            (score, matched_keywords)
        """
        
        text_lower = text.lower()
        words = text_lower.split()
        
        if not words:
            return 0.0, []
        
        # Find which keywords are present
        matches = []
        keyword_positions = defaultdict(list)
        
        for i, word in enumerate(words):
            for keyword in keywords:
                # Check for exact match or partial match
                if keyword in word or word in keyword:
                    if keyword not in matches:
                        matches.append(keyword)
                    keyword_positions[keyword].append(i)
        
        # 1. Keyword Coverage
        coverage = len(matches) / len(keywords) if keywords else 0
        
        # 2. Keyword Density
        total_keyword_occurrences = sum(len(positions) for positions in keyword_positions.values())
        density = total_keyword_occurrences / len(words) if words else 0
        
        # 3. Keyword Proximity
        proximity_score = 0.0
        if len(matches) > 1:
            # Calculate average distance between keyword occurrences
            all_positions = []
            for positions in keyword_positions.values():
                all_positions.extend(positions)
            all_positions.sort()
            
            if len(all_positions) > 1:
                distances = [
                    all_positions[i+1] - all_positions[i]
                    for i in range(len(all_positions) - 1)
                ]
                avg_distance = sum(distances) / len(distances)
                # Closer = better (inverse relationship)
                proximity_score = 1.0 / (1.0 + avg_distance / 10)
        
        # Strategy-based weighting
        if strategy == "precision":
            # Favor exact matches and high density
            score = (
                coverage * 0.6 +
                density * 0.3 +
                proximity_score * 0.1
            )
        elif strategy == "recall":
            # Favor coverage over density
            score = (
                coverage * 0.5 +
                density * 0.2 +
                proximity_score * 0.3
            )
        else:  # balanced
            score = (
                coverage * 0.5 +
                density * 0.3 +
                proximity_score * 0.2
            )
        
        return score, matches
    
    def _score_passages(
        self,
        passages: List[Passage],
        keywords: List[str],
        strategy: str
    ) -> List[Passage]:
        """
        Re-score passages with additional context-level factors.
        
        Additional factors:
        - Title match bonus
        - Instance/space priority (if configured)
        - Diversity bonus (different pages preferred)
        """
        
        for passage in passages:
            # Base score already calculated
            base_score = passage.score
            
            # Title match bonus
            title_words = set(passage.title.lower().split())
            keyword_set = set(keywords)
            title_matches = len(title_words & keyword_set)
            title_bonus = (title_matches / len(keywords)) * 0.2 if keywords else 0
            
            # Final score
            passage.score = min(base_score + title_bonus, 1.0)
        
        # Sort by score
        passages.sort(key=lambda p: p.score, reverse=True)
        
        return passages
    
    def _select_passages_with_budget(
        self,
        passages: List[Passage],
        token_budget: int,
        diversity_threshold: float
    ) -> List[Passage]:
        """
        Select best passages while:
        1. Staying within token budget
        2. Maintaining source diversity
        3. Avoiding redundancy
        """
        
        selected = []
        tokens_used = 0
        source_tokens = defaultdict(int)  # Track tokens per source
        
        for passage in passages:
            # Estimate tokens (rough: 1 token ≈ 0.75 words)
            passage_tokens = int(len(passage.text.split()) * 0.75)
            
            # Check token budget
            if tokens_used + passage_tokens > token_budget:
                continue
            
            # Check diversity (don't over-rely on one source)
            source_key = f"{passage.instance}:{passage.page_id}"
            source_ratio = (source_tokens[source_key] + passage_tokens) / token_budget
            
            if source_ratio > diversity_threshold and len(selected) > 0:
                # Skip this passage to maintain diversity
                continue
            
            # Check for redundancy with already selected passages
            if self._is_redundant(passage, selected):
                continue
            
            # Add passage
            selected.append(passage)
            tokens_used += passage_tokens
            source_tokens[source_key] += passage_tokens
        
        return selected
    
    def _is_redundant(
        self,
        passage: Passage,
        selected: List[Passage],
        similarity_threshold: float = 0.8
    ) -> bool:
        """
        Check if passage is too similar to already selected passages.
        Uses simple word overlap ratio.
        """
        
        if not selected:
            return False
        
        passage_words = set(passage.text.lower().split())
        
        for selected_passage in selected:
            selected_words = set(selected_passage.text.lower().split())
            
            # Calculate Jaccard similarity
            intersection = len(passage_words & selected_words)
            union = len(passage_words | selected_words)
            
            similarity = intersection / union if union > 0 else 0
            
            if similarity > similarity_threshold:
                return True
        
        return False
    
    def _format_context(self, passages: List[Passage]) -> str:
        """
        Format selected passages into final context string.
        
        Format:
        [Source 1: Title - Space]
        Passage text...
        [URL: ...]
        ---
        [Source 2: Title - Space]
        ...
        """
        
        context_parts = []
        
        for i, passage in enumerate(passages, 1):
            part = f"""[Source {i}: {passage.title} - {passage.space}]
{passage.text}
[URL: {passage.url}]"""
            
            context_parts.append(part)
        
        return "\n\n---\n\n".join(context_parts)
    
    def _build_sources_list(self, passages: List[Passage]) -> List[Dict]:
        """Build deduplicated sources list with passage info"""
        
        sources_dict = {}
        
        for passage in passages:
            source_key = f"{passage.instance}:{passage.page_id}"
            
            if source_key not in sources_dict:
                sources_dict[source_key] = {
                    'title': passage.title,
                    'url': passage.url,
                    'space': passage.space,
                    'instance': passage.instance,
                    'page_id': passage.page_id,
                    'passages': []
                }
            
            # Add passage info
            sources_dict[source_key]['passages'].append({
                'snippet': passage.snippet,
                'score': passage.score,
                'keywords': passage.keyword_matches
            })
        
        return list(sources_dict.values())
    
    def _calculate_metadata(
        self,
        passages: List[Passage],
        keywords: List[str],
        context_string: str
    ) -> ContextMetadata:
        """Calculate metadata about the built context"""
        
        # Count tokens (rough estimate)
        total_tokens = int(len(context_string.split()) * 0.75)
        
        # Count unique sources
        unique_sources = len(set(f"{p.instance}:{p.page_id}" for p in passages))
        
        # Calculate coverage (which keywords appear in selected passages)
        covered_keywords = set()
        for passage in passages:
            covered_keywords.update(passage.keyword_matches)
        
        coverage_score = len(covered_keywords) / len(keywords) if keywords else 0
        
        # Average passage score
        avg_score = sum(p.score for p in passages) / len(passages) if passages else 0
        
        return ContextMetadata(
            total_tokens=total_tokens,
            sources_used=unique_sources,
            passages_extracted=len(passages),
            coverage_score=coverage_score,
            avg_passage_score=avg_score
        )
    
    def _split_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences.
        
        Simple implementation - for production consider:
        - spaCy for better sentence boundary detection
        - NLTK's sentence tokenizer
        - Language-specific rules
        """
        
        # Split on common sentence boundaries
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        # Filter very short sentences (likely not real sentences)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 15]
        
        return sentences
    
    def _get_overlap_sentences(
        self,
        sentences: List[str],
        target_words: int
    ) -> List[str]:
        """Get last N sentences that fit within target word count"""
        
        overlap = []
        word_count = 0
        
        for sentence in reversed(sentences):
            sentence_words = len(sentence.split())
            
            if word_count + sentence_words <= target_words:
                overlap.insert(0, sentence)
                word_count += sentence_words
            else:
                break
        
        return overlap


# Example usage
"""
from app.rag.context_builder import AdvancedContextBuilder

# Initialize
builder = AdvancedContextBuilder(
    max_context_tokens=6000,
    min_passage_words=100,
    max_passage_words=400,
    max_passages_per_page=2,
    diversity_threshold=0.3
)

# Build context
context, sources, metadata = builder.build_context(
    query="How to configure OAuth2 in Confluence?",
    search_results=confluence_results,
    strategy="balanced"
)

print(f"Built context with {metadata.total_tokens} tokens")
print(f"Used {metadata.sources_used} sources")
print(f"Coverage: {metadata.coverage_score:.1%}")
print(f"Avg passage quality: {metadata.avg_passage_score:.2f}")

# Context is ready for LLM
response = await llm.generate(query=query, context=context)
"""
