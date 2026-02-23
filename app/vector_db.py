from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Tuple
import chromadb
from chromadb.config import Settings as ChromaSettings
from pydantic import BaseModel
import logging
from .config import settings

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


class VectorDatabase(ABC):
    @abstractmethod
    async def create_collection(self, name: str) -> bool:
        pass
    
    @abstractmethod
    async def add_documents(self, documents: List[Document]) -> bool:
        pass
    
    @abstractmethod
    async def search(self, query: str, limit: int = 10) -> List[VectorSearchResult]:
        pass
    
    @abstractmethod
    async def delete_documents(self, document_ids: List[str]) -> bool:
        pass
    
    @abstractmethod
    async def delete_by_metadata(self, metadata_filter: Dict[str, Any]) -> bool:
        pass


class ChromaVectorDatabase(VectorDatabase):
    def __init__(self):
        self.client = None
        self.collection = None
        self.collection_name = settings.chroma_collection_name
    
    async def initialize(self):
        try:
            # Initialize ChromaDB client
            if settings.chroma_mode == "local":
                logger.info(f"Initializing local ChromaDB at {settings.chroma_path}")
                self.client = chromadb.PersistentClient(path=settings.chroma_path)
            else:
                logger.info(f"Initializing ChromaDB client at {settings.chroma_host}:{settings.chroma_port}")
                self.client = chromadb.HttpClient(
                    host=settings.chroma_host,
                    port=settings.chroma_port
                )
            
            # Test connection
            heartbeat = self.client.heartbeat()
            logger.info(f"ChromaDB heartbeat: {heartbeat}")
            
            # Create or get collection
            await self.create_collection(self.collection_name)
            logger.info(f"ChromaDB initialized successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            return False
    
    async def create_collection(self, name: str) -> bool:
        try:
            # List existing collections first
            collections = self.client.list_collections()
            existing_names = [col.name for col in collections]
            
            embedding_fn = self._get_embedding_function()

            if name in existing_names:
                # Collection exists, get it
                self.collection = self.client.get_collection(name=name, embedding_function=embedding_fn)
                logger.info(f"Retrieved existing collection: {name}")
            else:
                # Create new collection
                self.collection = self.client.create_collection(name=name, embedding_function=embedding_fn)
                logger.info(f"Created new collection: {name}")
            
            # Verify collection is properly set
            if self.collection is None:
                logger.error("Collection is None after initialization")
                return False
                
            logger.info(f"Collection initialized successfully: {name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create/get collection {name}: {e}")
            return False
    
    def _get_embedding_function(self):
        if settings.embedding_provider == "openai":
            from chromadb.utils.embedding_functions import OpenAIEmbeddingFunction
            return OpenAIEmbeddingFunction(
                api_key=settings.openai_api_key,
                model_name=settings.openai_embedding_model
            )
        elif settings.embedding_provider == "ollama":
            from chromadb.utils.embedding_functions import OllamaEmbeddingFunction
            return OllamaEmbeddingFunction(
                url=f"{settings.ollama_host}/api/embeddings",
                model_name=settings.ollama_embedding_model
            )
        else:
            # Default to Local (ONNX/SentenceTransformers)
            from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
            return DefaultEmbeddingFunction()
    
    async def add_documents(self, documents: List[Document]) -> bool:
        try:
            if not self.collection:
                logger.error("Collection not initialized")
                return False
            
            ids = [doc.id for doc in documents]
            contents = [doc.content for doc in documents]
            metadatas = [doc.metadata for doc in documents]
            
            self.collection.add(
                ids=ids,
                documents=contents,
                metadatas=metadatas
            )
            
            logger.info(f"Added {len(documents)} documents to collection")
            return True
        except Exception as e:
            logger.error(f"Failed to add documents: {e}")
            return False
    
    async def search(self, query: str, limit: int = 10) -> List[VectorSearchResult]:
        try:
            if not self.collection:
                logger.error("Collection not initialized")
                return []
            
            results = self.collection.query(
                query_texts=[query],
                n_results=limit,
                include=["documents", "metadatas", "distances"]
            )
            
            search_results = []
            if results['ids'] and len(results['ids']) > 0:
                ids = results['ids'][0]
                documents = results['documents'][0]
                metadatas = results['metadatas'][0]
                distances = results['distances'][0]
                
                for i in range(len(ids)):
                    # Convert distance to similarity (lower distance = higher similarity)
                    similarity = max(0, 1 - distances[i])
                    
                    search_results.append(VectorSearchResult(
                        id=ids[i],
                        content=documents[i],
                        metadata=metadatas[i],
                        similarity_score=similarity
                    ))
            
            logger.info(f"Search returned {len(search_results)} results")
            return search_results
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []
    
    async def delete_documents(self, document_ids: List[str]) -> bool:
        try:
            if not self.collection:
                logger.error("Collection not initialized")
                return False
            
            self.collection.delete(ids=document_ids)
            logger.info(f"Deleted {len(document_ids)} documents")
            return True
        except Exception as e:
            logger.error(f"Failed to delete documents: {e}")
            return False
    
    async def delete_by_metadata(self, metadata_filter: Dict[str, Any]) -> bool:
        try:
            if not self.collection:
                logger.error("Collection not initialized")
                return False
            
            # ChromaDB where clause for metadata filtering
            where_clause = {}
            for key, value in metadata_filter.items():
                where_clause[key] = {"$eq": value}
            
            self.collection.delete(where=where_clause)
            logger.info(f"Deleted documents matching metadata filter: {metadata_filter}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete documents by metadata: {e}")
            return False


class VectorDBManager:
    def __init__(self):
        self.db: Optional[VectorDatabase] = None
        self._initialize_db()
    
    def _initialize_db(self):
        # For now, we only support ChromaDB, but this can be extended
        self.db = ChromaVectorDatabase()
    
    async def initialize(self) -> bool:
        if isinstance(self.db, ChromaVectorDatabase):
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
vector_db_manager = VectorDBManager()
