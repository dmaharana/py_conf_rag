# backend/rag/context_builder.py
"""
Context building strategies for keyword-based RAG.
No vector embeddings - relies on CQL search relevance.
"""

from typing import List, Dict, Any
import re
from bs4 import BeautifulSoup
from collections import Counter

class KeywordContextBuilder:
    """
    Build optimal context from CQL search results without embeddings.
    
    Strategies:
    1. Extract query-relevant passages (keyword proximity)
    2. Prioritize sections with query terms
    3. Respect token budget
    4. Maintain source attribution
    """
    
    def __init__(
        self,
        max_context_tokens: int = 8000,
        passage_window: int = 500,  # words per passage
        max_passages_per_page: int = 3
    ):
        self.max_context_tokens = max_context_tokens
        self.passage_window = passage_window
        self.max_passages_per_page = max_passages_per_page
    
    def build_context(
        self,
        query: str,
        search_results: List[Dict[str, Any]]
    ) -> tuple[str, List[Dict[str, Any]]]:
        """
        Build context from search results with intelligent passage extraction.
        
        Returns:
            (context_string, sources_with_passages)
        """
        
        # Extract query keywords
        query_keywords = self._extract_keywords(query)
        
        # Process each result to extract relevant passages
        all_passages = []
        sources = []
        
        for result in search_results:
            # Clean HTML content
            clean_content = self._clean_html(result['content'])
            
            # Extract passages containing query keywords
            passages = self._extract_relevant_passages(
                content=clean_content,
                keywords=query_keywords,
                max_passages=self.max_passages_per_page
            )
            
            for passage in passages:
                all_passages.append({
                    'text': passage['text'],
                    'score': passage['score'],
                    'source': {
                        'title': result['title'],
                        'url': result['url'],
                        'instance': result['instance'],
                        'space': result['space_name'],
                        'page_id': result['page_id']
                    }
                })
        
        # Sort passages by relevance score
        all_passages.sort(key=lambda x: x['score'], reverse=True)
        
        # Build context within token budget
        context_parts = []
        sources_used = []
        current_tokens = 0
        seen_sources = set()
        
        for passage in all_passages:
            passage_text = passage['text']
            passage_tokens = len(passage_text.split())
            
            # Check if adding this passage would exceed budget
            if current_tokens + passage_tokens > self.max_context_tokens:
                break
            
            # Add passage to context
            source_key = f"{passage['source']['instance']}:{passage['source']['page_id']}"
            
            context_parts.append(
                f"[Source: {passage['source']['title']} - {passage['source']['space']}]\n"
                f"{passage_text}\n"
                f"[URL: {passage['source']['url']}]\n"
            )
            
            current_tokens += passage_tokens
            
            # Track unique sources
            if source_key not in seen_sources:
                seen_sources.add(source_key)
                sources_used.append(passage['source'])
        
        # Build final context
        context = "\n---\n".join(context_parts)
        
        return context, sources_used
    
    def _extract_keywords(self, query: str) -> List[str]:
        """
        Extract meaningful keywords from query.
        Remove stop words and keep important terms.
        """
        # Common stop words
        stop_words = {
            'what', 'how', 'when', 'where', 'why', 'who', 'which',
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at',
            'to', 'for', 'of', 'with', 'by', 'from', 'is', 'are',
            'was', 'were', 'be', 'been', 'being', 'have', 'has',
            'had', 'do', 'does', 'did', 'can', 'could', 'should'
        }
        
        # Tokenize and clean
        words = re.findall(r'\b\w+\b', query.lower())
        
        # Remove stop words and short words
        keywords = [
            word for word in words 
            if word not in stop_words and len(word) > 2
        ]
        
        return keywords
    
    def _extract_relevant_passages(
        self,
        content: str,
        keywords: List[str],
        max_passages: int
    ) -> List[Dict[str, Any]]:
        """
        Extract passages that contain query keywords.
        
        Uses sliding window approach:
        1. Split content into sentences
        2. Create windows of N words
        3. Score windows by keyword density
        4. Return top-scoring windows
        """
        
        # Split into sentences
        sentences = self._split_into_sentences(content)
        
        if not sentences:
            return []
        
        # Create sliding windows
        windows = []
        window_sentences = []
        current_word_count = 0
        
        for sentence in sentences:
            word_count = len(sentence.split())
            
            if current_word_count + word_count > self.passage_window:
                # Window is full, score it
                window_text = ' '.join(window_sentences)
                score = self._score_passage(window_text, keywords)
                
                windows.append({
                    'text': window_text,
                    'score': score
                })
                
                # Start new window with overlap (keep last sentence)
                window_sentences = [window_sentences[-1]] if window_sentences else []
                current_word_count = len(window_sentences[0].split()) if window_sentences else 0
            
            window_sentences.append(sentence)
            current_word_count += word_count
        
        # Add final window
        if window_sentences:
            window_text = ' '.join(window_sentences)
            score = self._score_passage(window_text, keywords)
            windows.append({
                'text': window_text,
                'score': score
            })
        
        # Return top-scoring passages
        windows.sort(key=lambda x: x['score'], reverse=True)
        return windows[:max_passages]
    
    def _score_passage(self, passage: str, keywords: List[str]) -> float:
        """
        Score passage by keyword relevance.
        
        Scoring factors:
        1. Keyword count (how many keywords appear)
        2. Keyword frequency (how often they appear)
        3. Keyword proximity (how close together)
        """
        
        passage_lower = passage.lower()
        words = passage_lower.split()
        
        if not words:
            return 0.0
        
        # Factor 1: Keyword coverage (% of query keywords present)
        keywords_present = sum(1 for kw in keywords if kw in passage_lower)
        keyword_coverage = keywords_present / len(keywords) if keywords else 0
        
        # Factor 2: Keyword density (% of passage words that are keywords)
        keyword_count = sum(words.count(kw) for kw in keywords)
        keyword_density = keyword_count / len(words)
        
        # Factor 3: Keyword proximity (average distance between keywords)
        keyword_positions = []
        for i, word in enumerate(words):
            if word in keywords:
                keyword_positions.append(i)
        
        if len(keyword_positions) > 1:
            # Calculate average distance
            distances = [
                keyword_positions[i+1] - keyword_positions[i] 
                for i in range(len(keyword_positions)-1)
            ]
            avg_distance = sum(distances) / len(distances)
            # Closer keywords = higher score (inverse of distance)
            proximity_score = 1 / (1 + avg_distance / 10)
        else:
            proximity_score = 0.0
        
        # Weighted combination
        score = (
            keyword_coverage * 0.5 +
            keyword_density * 0.3 +
            proximity_score * 0.2
        )
        
        return score
    
    def _clean_html(self, html_content: str) -> str:
        """Remove HTML tags and extract clean text"""
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        
        # Get text
        text = soup.get_text()
        
        # Clean up whitespace
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)
        
        return text
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """
        Simple sentence splitting.
        For production, consider using spaCy or NLTK for better accuracy.
        """
        # Split on common sentence boundaries
        sentences = re.split(r'[.!?]+\s+', text)
        
        # Filter out very short sentences (likely not real sentences)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 20]
        
        return sentences


# backend/rag/result_reranker.py
"""
Re-rank CQL search results based on multiple signals.
Useful when CQL returns many results.
"""

class SearchResultReranker:
    """
    Re-rank CQL search results without embeddings.
    
    Uses multiple signals:
    1. CQL relevance score (if available)
    2. Freshness (newer pages rank higher)
    3. Space priority (configurable)
    4. Query keyword match quality
    """
    
    def __init__(
        self,
        freshness_weight: float = 0.2,
        keyword_weight: float = 0.5,
        space_weight: float = 0.3
    ):
        self.freshness_weight = freshness_weight
        self.keyword_weight = keyword_weight
        self.space_weight = space_weight
    
    def rerank(
        self,
        query: str,
        results: List[Dict[str, Any]],
        space_priorities: Dict[str, float] = None,
        max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Re-rank search results based on multiple signals.
        
        Args:
            query: User's search query
            results: CQL search results
            space_priorities: Optional dict mapping space_key -> priority (0-1)
            max_results: Maximum number of results to return
        
        Returns:
            Re-ranked results
        """
        
        query_keywords = self._extract_keywords(query)
        
        scored_results = []
        for result in results:
            # Calculate component scores
            keyword_score = self._calculate_keyword_score(
                result['title'],
                result['excerpt'],
                query_keywords
            )
            
            freshness_score = self._calculate_freshness_score(
                result.get('lastModified', '')
            )
            
            space_score = self._calculate_space_score(
                result['space_key'],
                space_priorities or {}
            )
            
            # Combined score
            final_score = (
                keyword_score * self.keyword_weight +
                freshness_score * self.freshness_weight +
                space_score * self.space_weight
            )
            
            scored_results.append({
                **result,
                'rerank_score': final_score,
                'score_breakdown': {
                    'keyword': keyword_score,
                    'freshness': freshness_score,
                    'space': space_score
                }
            })
        
        # Sort by final score
        scored_results.sort(key=lambda x: x['rerank_score'], reverse=True)
        
        return scored_results[:max_results]
    
    def _calculate_keyword_score(
        self,
        title: str,
        excerpt: str,
        keywords: List[str]
    ) -> float:
        """
        Score based on keyword matches in title and excerpt.
        Title matches weighted higher than excerpt matches.
        """
        
        title_lower = title.lower()
        excerpt_lower = excerpt.lower()
        
        # Title matches (weighted 2x)
        title_matches = sum(2 for kw in keywords if kw in title_lower)
        
        # Excerpt matches
        excerpt_matches = sum(1 for kw in keywords if kw in excerpt_lower)
        
        # Normalize
        max_possible = len(keywords) * 3  # 2 for title + 1 for excerpt
        score = (title_matches + excerpt_matches) / max_possible
        
        return min(score, 1.0)
    
    def _calculate_freshness_score(self, last_modified: str) -> float:
        """
        Score based on how recently the page was updated.
        """
        if not last_modified:
            return 0.5  # Default for unknown dates
        
        from datetime import datetime, timedelta
        
        try:
            modified_date = datetime.fromisoformat(last_modified.replace('Z', '+00:00'))
            age_days = (datetime.now(modified_date.tzinfo) - modified_date).days
            
            # Decay function: 1.0 for today, 0.5 at 180 days, 0.0 at 365+ days
            if age_days < 0:
                return 1.0
            elif age_days > 365:
                return 0.0
            else:
                return 1.0 - (age_days / 365) * 0.5
        
        except:
            return 0.5
    
    def _calculate_space_score(
        self,
        space_key: str,
        space_priorities: Dict[str, float]
    ) -> float:
        """
        Score based on space priority.
        Allows prioritizing certain spaces (e.g., official docs > personal spaces).
        """
        return space_priorities.get(space_key, 0.5)
    
    def _extract_keywords(self, query: str) -> List[str]:
        """Extract keywords from query (same as ContextBuilder)"""
        stop_words = {
            'what', 'how', 'when', 'where', 'why', 'who', 'which',
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at'
        }
        
        words = re.findall(r'\b\w+\b', query.lower())
        return [w for w in words if w not in stop_words and len(w) > 2]


# backend/api/routes/chat.py - UPDATED
"""
Updated chat endpoint using keyword-based context building.
"""

from app.rag.context_builder import KeywordContextBuilder
from app.rag.result_reranker import SearchResultReranker

@router.post("/")
async def chat(
    request: Request,
    chat_request: ChatRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Main RAG chat endpoint with improved keyword-based context"""
    
    # ... cost limit checks ...
    
    # Get user preferences and tokens
    preference_service = PreferenceService(db)
    user_preferences = await preference_service.get_user_preferences(current_user["id"])
    
    confluence_service = ConfluenceService(db)
    user_tokens = await confluence_service.get_user_tokens(current_user["id"])
    
    # Search Confluence
    search_service = ConfluenceSearchService()
    max_results = user_preferences.max_results if user_preferences else 10
    
    try:
        search_results = await search_service.search_with_preferences(
            query=chat_request.query,
            user_id=current_user["id"],
            user_preferences=user_preferences,
            user_tokens=user_tokens,
            max_results_per_instance=max_results * 2  # Get more for re-ranking
        )
    except Exception as e:
        logger.error(f"Search error: {e}")
        search_results = []
    
    if not search_results:
        raise HTTPException(
            status_code=404,
            detail="No relevant content found in Confluence"
        )
    
    # Re-rank results (optional but recommended)
    reranker = SearchResultReranker()
    
    # Get space priorities from user preferences if available
    space_priorities = user_preferences.space_priorities if user_preferences else {}
    
    reranked_results = reranker.rerank(
        query=chat_request.query,
        results=search_results,
        space_priorities=space_priorities,
        max_results=max_results
    )
    
    # Build context intelligently
    context_builder = KeywordContextBuilder(
        max_context_tokens=6000,  # Leave room for query + response
        passage_window=400,
        max_passages_per_page=2
    )
    
    context, sources = context_builder.build_context(
        query=chat_request.query,
        search_results=reranked_results
    )
    
    if not context:
        raise HTTPException(
            status_code=404,
            detail="Could not extract relevant context from search results"
        )
    
    # Generate streaming response
    llm_client = LLMClient()
    
    async def stream_response():
        input_tokens = len(context.split())
        output_tokens = 0
        
        # Track input cost
        await cost_tracker.track_usage(
            user_id=current_user["id"],
            model=llm_client.model,
            input_tokens=input_tokens,
            output_tokens=0
        )
        
        try:
            response = await llm_client.generate_response(
                query=chat_request.query,
                context=context,
                stream=True
            )
            
            async def generator():
                nonlocal output_tokens
                
                async for chunk in response:
                    if chunk.choices[0].delta.content:
                        content = chunk.choices[0].delta.content
                        output_tokens += len(content.split())
                        yield f"data: {json.dumps({'content': content})}\n\n"
                
                # Track output cost
                await cost_tracker.track_usage(
                    user_id=current_user["id"],
                    model=llm_client.model,
                    input_tokens=0,
                    output_tokens=output_tokens
                )
                
                # Send sources
                yield f"data: {json.dumps({'type': 'sources', 'data': sources})}\n\n"
                
                # Send metadata about context quality
                yield f"data: {json.dumps({
                    'type': 'metadata',
                    'data': {
                        'sources_used': len(sources),
                        'context_tokens': input_tokens,
                        'passages_extracted': len(sources)
                    }
                })}\n\n"
                
                yield f"data: {json.dumps({'type': 'done'})}\n\n"
            
            return StreamingResponse(generator(), media_type="text/event-stream")
        
        except Exception as e:
            logger.error(f"LLM generation error: {e}")
            
            async def error_generator():
                yield f"data: {json.dumps({'error': str(e)})}\n\n"
                yield f"data: {json.dumps({'type': 'done'})}\n\n"
            
            return StreamingResponse(error_generator(), media_type="text/event-stream")
    
    return await stream_response()
