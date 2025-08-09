# Arkheia

A Python-based application that transforms unstructured audio transcripts into a searchable, intelligent knowledge base using vector embeddings and RAG.

## Overview

Transform hours of audio content into an instantly searchable knowledge base. Upload transcript files (SRT/VTT), search with natural language, and get precise answers with direct links to specific timestamps in your source media.

**Key Features:**
- Upload SRT/VTT transcript files with metadata
- Vector-powered semantic search across content
- Timestamped links to exact moments in source media
- Automatic date extraction from transcript content
- Optional LLM integration for enhanced responses

# Status

✅ **Complete Python implementation** with FastAPI and ChromaDB
✅ **Multi-LLM provider support** via PydanticAI (OpenAI, Anthropic, Gemini, Groq, Ollama)
✅ **Docker deployment** ready
✅ **HTMX frontend** with responsive UI


## Architecture

```mermaid
graph TD
    A[HTMX Frontend] -->|HTTP Requests| B[Python FastAPI Backend]
    B -->|Vector Operations| C[ChromaDB]
    B -->|Optional| D[PydanticAI + Multiple LLM Providers]
    C -->|Embeddings| E[OpenAI/Gemini/Ollama Embeddings]
```

**Tech Stack:**
- **Frontend**: HTMX for reactive UI
- **Backend**: Python with FastAPI
- **Storage**: ChromaDB for vector storage
- **Processing**: SRT/VTT parsing with timestamp preservation
- **AI**: PydanticAI with multiple LLM provider support

## Quick Start

### Prerequisites
- Python 3.11 or later
- Docker and Docker Compose
- Optional: API keys for LLM providers (OpenAI, Anthropic, Gemini, Groq)

### Running Locally

1. **Clone and setup:**
   ```bash
   git clone <repository-url>
   cd arkheia
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Start ChromaDB:**
   ```bash
   docker compose up chromadb -d
   ```

3. **Start the application:**
   ```bash
   python -m app.main
   ```

4. **Access the application:**
   Open http://localhost:8080 in your browser

### Using Docker (Recommended)

1. **Start all services:**
   ```bash
   docker compose up -d
   ```

   **Note**: If you've made changes to the code, rebuild the container:
   ```bash
   docker compose up -d --build
   ```

2. **View logs:**
   ```bash
   docker compose logs -f arkheia
   ```

### Environment Variables

Create a `.env` file with your API keys:

```bash
# LLM Provider APIs (choose one or more)
OPENAI_API_KEY=your-openai-key
ANTHROPIC_API_KEY=your-anthropic-key  
GEMINI_API_KEY=your-gemini-key
GROQ_API_KEY=your-groq-key
OLLAMA_HOST=http://localhost:11434

# Provider Selection
LLM_PROVIDER=openai              # openai, anthropic, gemini, groq, ollama
EMBEDDING_PROVIDER=openai        # openai, gemini, ollama

# ChromaDB Configuration  
CHROMA_HOST=chromadb            # chromadb for Docker, localhost for local
CHROMA_PORT=8000
```

## Usage

1. **Upload transcripts**: Navigate to the upload form and provide:
   - Title for your content
   - Source media URL (YouTube, Vimeo, etc.)
   - SRT or VTT transcript file

2. **Search content**: Use the search interface to:
   - Ask natural language questions
   - Search for specific topics or keywords
   - Get results with clickable timestamps

3. **Access timestamps**: Click on any result to jump directly to that moment in your source media

## Development

### Project Structure
```
/
├── app/
│   ├── main.py                 # FastAPI server with routes
│   ├── config.py               # Configuration and settings
│   ├── transcript_processor.py # SRT/VTT parsing
│   ├── simple_vector_db.py     # ChromaDB integration
│   ├── search_service.py       # Search and RAG functionality
│   ├── llm_providers.py        # PydanticAI LLM integrations
│   └── vector_db.py            # Vector database interface
├── templates/                  # HTMX HTML templates
├── static/                     # Static files (CSS, JS)
├── requirements.txt            # Python dependencies
├── docker-compose.yml          # Container orchestration
├── Dockerfile                  # Container build instructions
└── TESTING.md                  # Testing and deployment guide
```

### Dependencies
```bash
pip install -r requirements.txt  # Install all Python dependencies
```

Key dependencies:
- `fastapi` - Web framework
- `chromadb` - Vector database
- `pydantic-ai` - Multi-LLM provider support
- `pysrt`, `webvtt-py` - Transcript parsing

### Development Commands
```bash
# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run application (development)
python -m app.main

# Run application (production)
uvicorn app.main:app --host 0.0.0.0 --port 8080

# Run tests
python -m pytest
```
