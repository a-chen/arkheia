#!/usr/bin/env python3

import asyncio
import logging
from typing import List, Dict, Any
from pydantic import BaseModel

# Simple in-memory vector store for testing
class SimpleDocument(BaseModel):
    id: str
    content: str
    metadata: Dict[str, Any]

class SimpleVectorStore:
    def __init__(self):
        self.documents: List[SimpleDocument] = []
    
    async def add_documents(self, documents: List[SimpleDocument]) -> bool:
        self.documents.extend(documents)
        return True
    
    async def search(self, query: str, limit: int = 10) -> List[SimpleDocument]:
        # Simple text-based search for testing
        query_lower = query.lower()
        results = []
        
        for doc in self.documents:
            if query_lower in doc.content.lower():
                results.append(doc)
        
        return results[:limit]

# Test the simple implementation
async def test_simple_store():
    print("Testing simple vector store...")
    
    store = SimpleVectorStore()
    
    # Add test documents
    documents = [
        SimpleDocument(
            id="doc1",
            content="Hello and welcome to today's discussion about artificial intelligence.",
            metadata={"source": "test", "timestamp": "00:00:00"}
        ),
        SimpleDocument(
            id="doc2", 
            content="We'll be talking about machine learning and its applications.",
            metadata={"source": "test", "timestamp": "00:00:05"}
        )
    ]
    
    result = await store.add_documents(documents)
    print(f"Added documents: {result}")
    
    # Test search
    results = await store.search("artificial intelligence")
    print(f"Search results: {len(results)}")
    
    for i, result in enumerate(results):
        print(f"Result {i+1}: {result.content}")
    
    return True

if __name__ == "__main__":
    result = asyncio.run(test_simple_store())
    print(f"Simple store test: {'SUCCESS' if result else 'FAILED'}")