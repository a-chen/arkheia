from typing import List, Optional
import logging
from .simple_vector_db import simple_vector_db_manager as vector_db_manager, VectorSearchResult
from .llm_providers import llm_manager, SearchResult, RAGResponse

logger = logging.getLogger(__name__)


class SearchService:
    def __init__(self):
        pass
    
    async def search(self, query: str, limit: int = 10) -> List[SearchResult]:
        """Perform vector search on transcripts."""
        try:
            # Search vector database
            vector_results = await vector_db_manager.search(query, limit)
            
            # Convert to SearchResult format
            search_results = [
                SearchResult(
                    text=result.content,
                    similarity_score=result.similarity_score,
                    metadata=result.metadata
                )
                for result in vector_results
            ]
            
            logger.info(f"Search for '{query}' returned {len(search_results)} results")
            return search_results
        
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []
    
    async def ask_question(self, question: str, limit: int = 5) -> RAGResponse:
        """Ask a question and get an AI-generated response based on search results."""
        try:
            # First, perform search to get relevant context
            search_results = await self.search(question, limit)
            
            if not search_results:
                return RAGResponse(
                    answer="I couldn't find any relevant information in the transcripts to answer your question.",
                    sources=[],
                    confidence=0.0
                )
            
            # Generate response using LLM
            response = await llm_manager.generate_response(question, search_results)
            
            logger.info(f"Generated response for question: '{question}'")
            return response
        
        except Exception as e:
            logger.error(f"Question answering failed: {e}")
            return RAGResponse(
                answer="I encountered an error while trying to answer your question. Please try again.",
                sources=[],
                confidence=0.0
            )


# Global instance
search_service = SearchService()