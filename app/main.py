from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from typing import List, Optional
import logging
import asyncio
from contextlib import asynccontextmanager

from .config import settings
from .simple_vector_db import simple_vector_db_manager as vector_db_manager, Document
from .transcript_processor import transcript_processor
from .llm_providers import llm_manager, SearchResult
from .search_service import search_service

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting Arkheia Transcript Search Hub")
    
    # Initialize vector database
    success = await vector_db_manager.initialize()
    if not success:
        logger.error("Failed to initialize vector database")
        # You might want to exit here or handle this gracefully
    
    yield
    
    # Shutdown
    logger.info("Shutting down Arkheia")


app = FastAPI(
    title="Arkheia - Transcript Search Hub",
    description="Transform unstructured audio transcripts into a searchable, intelligent knowledge base",
    version="1.0.0",
    lifespan=lifespan
)

# Templates
templates = Jinja2Templates(directory="templates")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Main page with search interface and upload form."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/upload")
async def upload_transcript(
    request: Request,
    file: UploadFile = File(...),
    title: str = Form(...),
    source_url: Optional[str] = Form(None)
):
    """Upload and process a transcript file."""
    try:
        # Validate file type
        if not file.filename.lower().endswith(('.srt', '.vtt')):
            raise HTTPException(status_code=400, detail="Only SRT and VTT files are supported")
        
        # Check file size
        content = await file.read()
        if len(content) > settings.max_file_size:
            raise HTTPException(status_code=400, detail="File too large")
        
        # Process the transcript
        file_content = content.decode('utf-8')
        chunks, metadata = transcript_processor.process_file(
            file_content, file.filename, title, source_url
        )
        
        if not chunks:
            raise HTTPException(status_code=400, detail="No valid content found in transcript")
        
        # Convert to Document objects for vector database
        documents = [
            Document(
                id=chunk.id,
                content=chunk.text,
                metadata=chunk.metadata
            )
            for chunk in chunks
        ]
        
        # Add to vector database
        success = await vector_db_manager.add_documents(documents)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to store transcript in database")
        
        logger.info(f"Successfully processed '{title}': {len(chunks)} chunks")
        
        return templates.TemplateResponse("upload_success.html", {
            "request": request,
            "title": title,
            "chunk_count": len(chunks),
            "duration": metadata.duration
        })
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@app.post("/search")
async def search_transcripts(request: Request, query: str = Form(...)):
    """Search through uploaded transcripts."""
    try:
        if not query.strip():
            raise HTTPException(status_code=400, detail="Search query cannot be empty")
        
        # Perform vector search
        results = await search_service.search(query)
        
        return templates.TemplateResponse("search_results.html", {
            "request": request,
            "query": query,
            "results": results,
            "result_count": len(results)
        })
    
    except Exception as e:
        logger.error(f"Search error: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@app.post("/ask")
async def ask_question(request: Request, question: str = Form(...)):
    """Ask a question and get an AI-generated response based on transcript content."""
    try:
        if not question.strip():
            raise HTTPException(status_code=400, detail="Question cannot be empty")
        
        # Perform search and generate response
        response = await search_service.ask_question(question)
        
        return templates.TemplateResponse("rag_response.html", {
            "request": request,
            "question": question,
            "response": response
        })
    
    except Exception as e:
        logger.error(f"RAG error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate response: {str(e)}")


@app.get("/api/search")
async def api_search(q: str, limit: int = 10):
    """API endpoint for search."""
    try:
        results = await search_service.search(q, limit)
        return {
            "query": q,
            "results": [
                {
                    "text": r.text,
                    "similarity_score": r.similarity_score,
                    "metadata": r.metadata
                }
                for r in results
            ]
        }
    except Exception as e:
        logger.error(f"API search error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/providers")
async def get_providers():
    """Get available LLM providers and current selection."""
    return {
        "current": settings.llm_provider,
        "available": ["openai", "anthropic", "gemini", "groq", "ollama"],
        "embedding_provider": settings.embedding_provider
    }


@app.post("/api/providers/switch")
async def switch_provider(provider: str = Form(...)):
    """Switch LLM provider."""
    try:
        success = llm_manager.switch_provider(provider)
        if success:
            return {"success": True, "provider": provider}
        else:
            raise HTTPException(status_code=400, detail=f"Failed to switch to {provider}")
    except Exception as e:
        logger.error(f"Provider switch error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "vector_db": "connected" if vector_db_manager.db else "disconnected",
        "llm_provider": settings.llm_provider
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.host, port=settings.port, reload=True)