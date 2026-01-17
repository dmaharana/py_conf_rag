# backend/api/routes/chat.py - COMPLETE INTEGRATION
"""
Complete chat endpoint integrating:
1. Advanced CQL query building
2. Smart context building
3. LLM generation
4. Cost tracking
5. Rate limiting
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
import json
import logging

from app.core.deps import get_db, get_current_user
from app.schemas.chat import ChatRequest, ChatResponse
from app.confluence.search import EnhancedConfluenceSearchService
from app.rag.context_builder import AdvancedContextBuilder
from app.llm.client import LLMClient
from app.llm.cost_tracker import PostgresCostTracker
from app.services.preference_service import PreferenceService
from app.services.confluence_service import ConfluenceService
from app.utils.logger import StructuredLogger

router = APIRouter()
logger = StructuredLogger(__name__)

@router.post("/chat")
async def chat(
    request: Request,
    chat_request: ChatRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Advanced RAG chat endpoint.
    
    Flow:
    1. Validate user and check cost limits
    2. Get user preferences and Confluence tokens
    3. Build optimized CQL query
    4. Execute search across instances
    5. Extract relevant passages from results
    6. Build optimized context within token budget
    7. Generate LLM response with streaming
    8. Track costs and return metadata
    """
    
    user_id = current_user["id"]
    query = chat_request.query
    
    logger.info(
        "Chat request received",
        user_id=user_id,
        query_length=len(query)
    )
    
    # === STEP 1: Cost Limit Check ===
    cost_tracker = PostgresCostTracker(db)
    
    try:
        limits = await cost_tracker.check_limits(user_id)
    except Exception as e:
        logger.error("Cost limit check failed", error=str(e))
        raise HTTPException(
            status_code=500,
            detail="Failed to check cost limits"
        )
    
    if not limits["within_daily_limit"]:
        logger.warning(
            "User exceeded daily cost limit",
            user_id=user_id,
            cost=limits["user_daily_cost"]
        )
        raise HTTPException(
            status_code=429,
            detail=f"Daily cost limit reached: ${limits['user_daily_cost']:.2f}"
        )
    
    if not limits["within_monthly_limit"]:
        logger.warning("System exceeded monthly cost limit")
        raise HTTPException(
            status_code=503,
            detail="System cost limit reached. Please try again later."
        )
    
    # === STEP 2: Get User Context ===
    preference_service = PreferenceService(db)
    confluence_service = ConfluenceService(db)
    
    try:
        user_preferences = await preference_service.get_user_preferences(user_id)
        user_tokens = await confluence_service.get_user_tokens(user_id)
    except Exception as e:
        logger.error("Failed to get user context", error=str(e))
        user_preferences = None
        user_tokens = {}
    
    # === STEP 3: Enhanced Search ===
    search_service = EnhancedConfluenceSearchService(db)
    
    # Determine search strategy based on query characteristics
    use_expansion = len(query.split()) > 5  # Use expansion for complex queries
    boost_recent = True  # Generally prefer recent content
    
    try:
        logger.info("Starting Confluence search", query=query)
        
        search_results = await search_service.smart_search(
            query=query,
            user_id=user_id,
            user_preferences=user_preferences,
            user_tokens=user_tokens,
            max_results=15,  # Get more results for better context building
            use_query_expansion=use_expansion,
            boost_recent=boost_recent,
            max_age_days=365
        )
        
        logger.info(
            "Search completed",
            results_count=len(search_results)
        )
        
    except Exception as e:
        logger.error("Search failed", error=str(e), query=query)
        raise HTTPException(
            status_code=500,
            detail=f"Search failed: {str(e)}"
        )
    
    if not search_results:
        logger.warning("No search results found", query=query)
        raise HTTPException(
            status_code=404,
            detail="No relevant content found in Confluence"
        )
    
    # === STEP 4: Build Optimized Context ===
    context_builder = AdvancedContextBuilder(
        max_context_tokens=6000,  # Leave room for query and response
        min_passage_words=100,
        max_passage_words=400,
        passage_overlap_words=50,
        max_passages_per_page=2,
        diversity_threshold=0.35
    )
    
    # Determine strategy based on result count and query
    if len(search_results) < 5:
        strategy = "recall"  # Few results, include more context
    elif len(query.split()) > 10:
        strategy = "precision"  # Complex query, be precise
    else:
        strategy = "balanced"
    
    try:
        logger.info("Building context", strategy=strategy)
        
        context, sources, metadata = context_builder.build_context(
            query=query,
            search_results=search_results,
            strategy=strategy
        )
        
        logger.info(
            "Context built successfully",
            tokens=metadata.total_tokens,
            sources=metadata.sources_used,
            passages=metadata.passages_extracted,
            coverage=f"{metadata.coverage_score:.1%}",
            avg_quality=f"{metadata.avg_passage_score:.2f}"
        )
        
    except Exception as e:
        logger.error("Context building failed", error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Failed to build context: {str(e)}"
        )
    
    if not context:
        logger.warning("No relevant passages extracted")
        raise HTTPException(
            status_code=404,
            detail="Could not extract relevant information from search results"
        )
    
    # Check context quality
    if metadata.coverage_score < 0.3:
        logger.warning(
            "Low context quality",
            coverage=metadata.coverage_score
        )
        # Continue anyway but log for monitoring
    
    # === STEP 5: Generate LLM Response with Streaming ===
    llm_client = LLMClient()
    
    async def stream_response():
        """Generator for streaming response"""
        
        input_tokens = metadata.total_tokens
        output_tokens = 0
        
        # Track input cost immediately
        try:
            await cost_tracker.track_usage(
                user_id=user_id,
                model=llm_client.model,
                input_tokens=input_tokens,
                output_tokens=0
            )
        except Exception as e:
            logger.error("Failed to track input cost", error=str(e))
        
        try:
            # Generate response with streaming
            logger.info("Starting LLM generation")
            
            response = await llm_client.generate_response(
                query=query,
                context=context,
                stream=True,
                max_tokens=2000
            )
            
            # Stream response chunks
            async def generate_chunks():
                nonlocal output_tokens
                
                try:
                    async for chunk in response:
                        if chunk.choices[0].delta.content:
                            content = chunk.choices[0].delta.content
                            output_tokens += len(content.split())
                            
                            yield f"data: {json.dumps({'type': 'content', 'data': content})}\n\n"
                    
                    # Track output cost
                    await cost_tracker.track_usage(
                        user_id=user_id,
                        model=llm_client.model,
                        input_tokens=0,
                        output_tokens=output_tokens
                    )
                    
                    logger.info(
                        "LLM generation completed",
                        input_tokens=input_tokens,
                        output_tokens=output_tokens
                    )
                    
                    # Send sources
                    yield f"data: {json.dumps({'type': 'sources', 'data': sources})}\n\n"
                    
                    # Send metadata
                    metadata_dict = {
                        'sources_used': metadata.sources_used,
                        'passages_extracted': metadata.passages_extracted,
                        'context_tokens': input_tokens,
                        'output_tokens': output_tokens,
                        'coverage': f"{metadata.coverage_score:.1%}",
                        'avg_passage_quality': f"{metadata.avg_passage_score:.2f}"
                    }
                    yield f"data: {json.dumps({'type': 'metadata', 'data': metadata_dict})}\n\n"
                    
                    # Send done signal
                    yield f"data: {json.dumps({'type': 'done'})}\n\n"
                
                except Exception as e:
                    logger.error("Error during streaming", error=str(e))
                    yield f"data: {json.dumps({'type': 'error', 'data': str(e)})}\n\n"
                    yield f"data: {json.dumps({'type': 'done'})}\n\n"
            
            return StreamingResponse(
                generate_chunks(),
                media_type="text/event-stream"
            )
        
        except Exception as e:
            logger.error("LLM generation failed", error=str(e))
            
            async def error_response():
                yield f"data: {json.dumps({'type': 'error', 'data': str(e)})}\n\n"
                yield f"data: {json.dumps({'type': 'done'})}\n\n"
            
            return StreamingResponse(
                error_response(),
                media_type="text/event-stream"
            )
    
    return await stream_response()


# ============================================================================
# TESTING UTILITIES
# ============================================================================

# tests/test_cql_builder.py
"""
Test suite for CQL query builder.
"""

import pytest
from app.confluence.cql_builder import AdvancedCQLBuilder, SearchField, CQLFilter, SearchOperator

class TestCQLBuilder:
    """Test CQL query construction"""
    
    def setup_method(self):
        self.builder = AdvancedCQLBuilder()
    
    def test_simple_query(self):
        """Test basic query building"""
        cql = self.builder.build_query(
            user_query="deployment guide",
            spaces=["DEV"]
        )
        
        # Should search in title OR text
        assert "title ~" in cql or "text ~" in cql
        assert 'space = "DEV"' in cql
        assert "type = page" in cql
    
    def test_phrase_detection(self):
        """Test quoted phrase handling"""
        cql = self.builder.build_query(
            user_query='"OAuth2 authentication"',
            spaces=["DOC"]
        )
        
        # Should preserve phrase
        assert 'OAuth2 authentication' in cql
    
    def test_multi_space_filter(self):
        """Test multiple space filtering"""
        cql = self.builder.build_query(
            user_query="kubernetes",
            spaces=["DEV", "OPS", "DOC"]
        )
        
        # Should have OR between spaces
        assert 'space = "DEV"' in cql
        assert 'space = "OPS"' in cql
        assert " OR " in cql
    
    def test_date_filter(self):
        """Test date range filtering"""
        from datetime import datetime, timedelta
        
        start_date = datetime.now() - timedelta(days=30)
        
        cql = self.builder.build_query(
            user_query="api changes",
            max_age_days=30
        )
        
        assert "lastModified >=" in cql
    
    def test_stop_word_removal(self):
        """Test that stop words are filtered"""
        cql = self.builder.build_query(
            user_query="how to configure the API"
        )
        
        # "how", "to", "the" should be removed or optional
        # "configure" and "API" should be present
        assert "configure" in cql.lower()
        assert "api" in cql.lower()
    
    def test_technical_keyword_preservation(self):
        """Test that technical terms are preserved"""
        cql = self.builder.build_query(
            user_query="REST API OAuth2 JWT"
        )
        
        # Technical terms should all be present
        assert "rest" in cql.lower() or "REST" in cql
        assert "oauth" in cql.lower() or "OAuth" in cql
        assert "jwt" in cql.lower() or "JWT" in cql


# tests/test_context_builder.py
"""
Test suite for context building.
"""

import pytest
from app.rag.context_builder import AdvancedContextBuilder

class TestContextBuilder:
    """Test context building logic"""
    
    def setup_method(self):
        self.builder = AdvancedContextBuilder(
            max_context_tokens=1000,
            min_passage_words=50,
            max_passage_words=200
        )
    
    def test_keyword_extraction(self):
        """Test keyword extraction from query"""
        keywords = self.builder._extract_keywords(
            "How to configure OAuth2 authentication in Confluence?"
        )
        
        # Should extract meaningful terms
        assert "configure" in keywords or "oauth2" in keywords
        assert "authentication" in keywords or "confluence" in keywords
        
        # Should filter stop words
        assert "how" not in keywords
        assert "to" not in keywords
        assert "in" not in keywords
    
    def test_passage_extraction(self):
        """Test passage extraction from long text"""
        
        # Mock search result
        long_text = """
        Introduction to OAuth2 authentication in Confluence.
        OAuth2 is a protocol that allows applications to authenticate users.
        To configure OAuth2, you need to set up client credentials.
        The configuration involves several steps.
        First, create an application in your identity provider.
        Second, configure the OAuth2 settings in Confluence.
        Third, test the authentication flow to ensure it works.
        Additional configuration may be needed for SSO.
        """ * 10  # Make it long
        
        search_result = {
            'page_id': '123',
            'title': 'OAuth2 Guide',
            'url': 'http://example.com/page',
            'instance': 'cloud1',
            'space_name': 'DEV',
            'content': long_text
        }
        
        context, sources, metadata = self.builder.build_context(
            query="How to configure OAuth2?",
            search_results=[search_result],
            strategy="balanced"
        )
        
        # Should extract relevant passages
        assert context
        assert "oauth2" in context.lower()
        assert "configure" in context.lower()
        
        # Should respect token budget
        assert metadata.total_tokens <= self.builder.max_context_tokens
        
        # Should have source attribution
        assert len(sources) > 0
        assert sources[0]['title'] == 'OAuth2 Guide'
    
    def test_diversity_enforcement(self):
        """Test that context doesn't over-rely on one source"""
        
        # Multiple results from same source
        results = []
        for i in range(10):
            results.append({
                'page_id': 'same-page',
                'title': 'Guide',
                'url': 'http://example.com',
                'instance': 'cloud1',
                'space_name': 'DEV',
                'content': f'Section {i}: deployment kubernetes docker container pod ' * 50
            })
        
        context, sources, metadata = self.builder.build_context(
            query="kubernetes deployment",
            search_results=results,
            strategy="balanced"
        )
        
        # Should limit passages from single source
        # (diversity_threshold = 0.3, so max 30% from one source)
        # Hard to test exactly, but should have used fewer than all 10 results
        assert metadata.passages_extracted < 10
    
    def test_redundancy_detection(self):
        """Test that duplicate passages are filtered"""
        
        # Same content repeated
        duplicate_content = "Deploy Kubernetes applications using Docker containers" * 20
        
        results = [
            {
                'page_id': f'page-{i}',
                'title': f'Guide {i}',
                'url': f'http://example.com/{i}',
                'instance': 'cloud1',
                'space_name': 'DEV',
                'content': duplicate_content
            }
            for i in range(5)
        ]
        
        context, sources, metadata = self.builder.build_context(
            query="kubernetes docker",
            search_results=results,
            strategy="balanced"
        )
        
        # Should deduplicate
        # Exact behavior depends on threshold, but should use < 5 sources
        assert metadata.sources_used < len(results)


# tests/integration/test_full_rag_flow.py
"""
Integration test for complete RAG flow.
"""

import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_full_chat_flow(test_client, auth_token):
    """Test complete chat flow from query to response"""
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/chat",
            json={
                "query": "How to configure OAuth2 authentication?"
            },
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200
        
        # Collect streaming response
        full_response = ""
        sources_received = False
        metadata_received = False
        
        async for line in response.aiter_lines():
            if line.startswith("data: "):
                data = json.loads(line[6:])
                
                if data['type'] == 'content':
                    full_response += data['data']
                elif data['type'] == 'sources':
                    sources_received = True
                    assert len(data['data']) > 0
                elif data['type'] == 'metadata':
                    metadata_received = True
                    assert 'sources_used' in data['data']
        
        # Verify complete response
        assert len(full_response) > 0
        assert sources_received
        assert metadata_received


# ============================================================================
# MONITORING & DEBUGGING
# ============================================================================

# backend/utils/rag_debugger.py
"""
Debugging utilities for RAG pipeline.
"""

from typing import Dict, Any, List
import json
from datetime import datetime

class RAGDebugger:
    """
    Debug RAG pipeline by logging intermediate results.
    Useful for understanding why certain results were/weren't selected.
    """
    
    def __init__(self, output_file: str = None):
        self.output_file = output_file
        self.debug_data = {
            'timestamp': datetime.now().isoformat(),
            'steps': []
        }
    
    def log_step(
        self,
        step_name: str,
        data: Dict[str, Any]
    ):
        """Log a step in the RAG pipeline"""
        self.debug_data['steps'].append({
            'step': step_name,
            'timestamp': datetime.now().isoformat(),
            'data': data
        })
    
    def log_cql_query(self, query: str, cql: str):
        """Log CQL query construction"""
        self.log_step('cql_construction', {
            'user_query': query,
            'cql_query': cql
        })
    
    def log_search_results(self, results: List[Dict]):
        """Log search results"""
        self.log_step('search_results', {
            'count': len(results),
            'results': [
                {
                    'title': r['title'],
                    'instance': r['instance'],
                    'space': r['space_name'],
                    'score': r.get('relevance_score', 0)
                }
                for r in results[:10]  # Top 10 only
            ]
        })
    
    def log_passages(self, passages: List[Any]):
        """Log extracted passages"""
        self.log_step('passage_extraction', {
            'count': len(passages),
            'passages': [
                {
                    'title': p.title,
                    'score': p.score,
                    'snippet': p.snippet,
                    'keywords': p.keyword_matches
                }
                for p in passages[:5]  # Top 5
            ]
        })
    
    def log_context_metadata(self, metadata: Any):
        """Log context building metadata"""
        self.log_step('context_building', {
            'tokens': metadata.total_tokens,
            'sources': metadata.sources_used,
            'passages': metadata.passages_extracted,
            'coverage': metadata.coverage_score,
            'avg_quality': metadata.avg_passage_score
        })
    
    def save(self):
        """Save debug data to file"""
        if self.output_file:
            with open(self.output_file, 'w') as f:
                json.dump(self.debug_data, f, indent=2)
    
    def print_summary(self):
        """Print summary to console"""
        print("\n=== RAG Pipeline Debug Summary ===")
        for step in self.debug_data['steps']:
            print(f"\n{step['step']}:")
            print(json.dumps(step['data'], indent=2))


# Usage in chat endpoint
"""
# Add at the start of chat endpoint
debugger = RAGDebugger(output_file=f'debug/chat_{user_id}_{timestamp}.json')

# Log each step
debugger.log_cql_query(query, cql)
debugger.log_search_results(search_results)
debugger.log_passages(all_passages)
debugger.log_context_metadata(metadata)

# Save at the end
debugger.save()
"""
