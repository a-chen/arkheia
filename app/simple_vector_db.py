from typing import List, Dict, Any, Optional
from pydantic import BaseModel
import logging
import re

logger = logging.getLogger(__name__)


class Document(BaseModel):
    id: str
    content: str
    metadata: Dict[str, Any]


class VectorSearchResult(BaseModel):
    id: str
    content: str
    metadata: Dict[str, Any]
    similarity_score: float


class SimpleVectorDatabase:
    """Simple in-memory vector database for testing/demo purposes."""
    
    def __init__(self):
        self.documents: List[Document] = []
        self.initialized = False
    
    async def initialize(self) -> bool:
        """Initialize the simple vector database."""
        try:
            logger.info("Initializing simple in-memory vector database")
            self.documents = []
            self.initialized = True
            return True
        except Exception as e:
            logger.error(f"Failed to initialize simple vector database: {e}")
            return False
    
    async def add_documents(self, documents: List[Document]) -> bool:
        """Add documents to the database."""
        try:
            if not self.initialized:
                logger.error("Database not initialized")
                return False
            
            self.documents.extend(documents)
            logger.info(f"Added {len(documents)} documents to simple vector database")
            return True
        except Exception as e:
            logger.error(f"Failed to add documents: {e}")
            return False
    
    async def search(self, query: str, limit: int = 10) -> List[VectorSearchResult]:
        """Search for documents using simple text matching."""
        try:
            if not self.initialized:
                logger.error("Database not initialized")
                return []
            
            query_lower = query.lower()
            query_words = set(re.findall(r'\w+', query_lower))
            results = []
            
            for doc in self.documents:
                content_lower = doc.content.lower()
                content_words = set(re.findall(r'\w+', content_lower))
                
                # Simple scoring based on word overlap
                if query_words:
                    overlap = query_words.intersection(content_words)
                    score = len(overlap) / len(query_words)
                else:
                    score = 0.0
                
                # Also check for phrase matches
                if query_lower in content_lower:
                    score = max(score, 0.8)
                
                if score > 0:
                    results.append(VectorSearchResult(
                        id=doc.id,
                        content=doc.content,
                        metadata=doc.metadata,
                        similarity_score=score
                    ))
            
            # Sort by score descending
            results.sort(key=lambda x: x.similarity_score, reverse=True)
            
            logger.info(f"Search for '{query}' returned {len(results[:limit])} results")
            return results[:limit]
        
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []
    
    async def delete_documents(self, document_ids: List[str]) -> bool:
        """Delete documents by IDs."""
        try:
            if not self.initialized:
                logger.error("Database not initialized")
                return False
            
            original_count = len(self.documents)
            self.documents = [doc for doc in self.documents if doc.id not in document_ids]
            deleted_count = original_count - len(self.documents)
            
            logger.info(f"Deleted {deleted_count} documents")
            return True
        except Exception as e:
            logger.error(f"Failed to delete documents: {e}")
            return False
    
    async def delete_by_metadata(self, metadata_filter: Dict[str, Any]) -> bool:
        """Delete documents by metadata filter."""
        try:
            if not self.initialized:
                logger.error("Database not initialized")
                return False
            
            original_count = len(self.documents)
            
            def matches_filter(doc_metadata: Dict[str, Any]) -> bool:
                for key, value in metadata_filter.items():
                    if key not in doc_metadata or doc_metadata[key] != value:
                        return False
                return True
            
            self.documents = [doc for doc in self.documents if not matches_filter(doc.metadata)]
            deleted_count = original_count - len(self.documents)
            
            logger.info(f"Deleted {deleted_count} documents matching filter: {metadata_filter}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete documents by metadata: {e}")
            return False


class SimpleVectorDBManager:
    def __init__(self):
        self.db: Optional[SimpleVectorDatabase] = None
        self._initialize_db()
    
    def _initialize_db(self):
        self.db = SimpleVectorDatabase()
    
    async def initialize(self) -> bool:
        if self.db:
            return await self.db.initialize()
        return False
    
    async def add_documents(self, documents: List[Document]) -> bool:
        if not self.db:
            logger.error("Vector database not initialized")
            return False
        return await self.db.add_documents(documents)
    
    async def search(self, query: str, limit: int = 10) -> List[VectorSearchResult]:
        if not self.db:
            logger.error("Vector database not initialized")
            return []
        return await self.db.search(query, limit)
    
    async def delete_documents(self, document_ids: List[str]) -> bool:
        if not self.db:
            logger.error("Vector database not initialized")
            return False
        return await self.db.delete_documents(document_ids)
    
    async def delete_by_metadata(self, metadata_filter: Dict[str, Any]) -> bool:
        if not self.db:
            logger.error("Vector database not initialized")
            return False
        return await self.db.delete_by_metadata(metadata_filter)


# Global instance
simple_vector_db_manager = SimpleVectorDBManager()