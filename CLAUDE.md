# Arkheia - Transcript Search Hub

A Go-based application that transforms unstructured audio transcripts into a searchable, intelligent knowledge base using vector embeddings and RAG (Retrieval-Augmented Generation).

## Project Overview

**Core Value**: Intelligent knowledge retrieval from spoken content. Users can search through audio transcripts and get precise, contextually rich answers with direct links back to the source audio at exact timestamps.

## Architecture

- **Frontend**: HTMX for reactive UI
- **Backend**: Go HTTP server with Gorilla Mux router
- **Database**: ChromaDB for vector storage and embeddings
- **Processing**: SRT/VTT transcript parsing with timestamp preservation
- **Enhancement**: Optional LLM API integration for RAG responses

## Tech Stack

### Dependencies
```bash
go get github.com/amikos-tech/chroma-go  # ChromaDB client
go get github.com/asticode/go-astisub   # SRT/VTT parsing
go get github.com/gorilla/mux           # Router
```

### Development Commands
```bash
# Initialize database schema
sqlite3 ./data/arkheia.db < schema.sql

# Start development server
go run main.go

# Build application
go build -o arkheia

# Run with Docker
docker-compose up -d

# Test application
go test ./...
```

### Project Structure
```
/
├── main.go              # Main server entry point
├── schema.sql           # SQLite database schema
├── models.go            # Data structures
├── upload_handler.go    # Transcript upload processing
├── search_handler.go    # Search and RAG responses
├── parser.go            # SRT/VTT transcript parsing
├── date_parser.go       # Date extraction from content
├── url_builder.go       # Timestamped media link generation
├── docker-compose.yml   # Container orchestration
└── templates/           # HTMX HTML templates
```

## Key Features

1. **Transcript Upload**: Supports SRT/VTT files with metadata extraction
2. **Vector Search**: ChromaDB-powered semantic search across transcript chunks
3. **Timestamped Links**: Direct links to specific moments in source media
4. **Date Detection**: Automatic extraction of dates from transcript content
5. **RAG Enhancement**: LLM-powered contextual responses

## Data Model

### TranscriptChunk
- ID: Unique identifier
- Text: Transcript segment content
- Metadata: Timestamp, source URL, title, dates

### Metadata Fields
- Start/End: Timestamp boundaries (seconds)
- SourceURL: Original media URL
- Title: User-provided content title
- UploadDate: Processing timestamp
- SourceDate: Extracted content date

## Development Phases

**Phase 0**: Basic setup with Docker Compose, Go HTTP server, SQLite, HTMX interface
**Phase 1**: ChromaDB integration and transcript parsing
**Phase 2**: Vector search implementation
**Phase 3**: Metadata enhancement and UI improvements
**Phase 4**: RAG integration and advanced features

## Running the Application

1. Start ChromaDB: `docker-compose up chromadb -d`
2. Run Go server: `go run main.go`
3. Access at: `http://localhost:8080`

## Environment Variables

- `CHROMA_HOST`: ChromaDB server host (default: localhost:8000)
- `LLM_API_KEY`: Optional LLM API key for RAG features
- `PORT`: Server port (default: 8080)