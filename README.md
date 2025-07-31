# Arkheia

A Go-based application that transforms unstructured audio transcripts into a searchable, intelligent knowledge base using vector embeddings and RAG.

## Overview

Transform hours of audio content into an instantly searchable knowledge base. Upload transcript files (SRT/VTT), search with natural language, and get precise answers with direct links to specific timestamps in your source media.

**Key Features:**
- Upload SRT/VTT transcript files with metadata
- Vector-powered semantic search across content
- Timestamped links to exact moments in source media
- Automatic date extraction from transcript content
- Optional LLM integration for enhanced responses

# Status

- [ ] Get ollama local text embedding to work


## Architecture

```mermaid
graph TD
    A[HTMX Frontend] -->|HTTP Requests| B[Go Backend]
    B -->|Vector Operations| C[chromem-go Embedded DB]
    B -->|Optional| D[LLM API]
    C -->|Embeddings| E[OpenAI/Local Embeddings]
```

**Tech Stack:**
- **Frontend**: HTMX for reactive UI
- **Backend**: Go with Gorilla Mux router
- **Storage**: chromem-go embedded vector database
- **Processing**: SRT/VTT parsing with timestamp preservation

## Quick Start

### Prerequisites
- Go 1.23 or later
- Optional: OpenAI API key for embeddings (set `OPENAI_API_KEY` environment variable)

### Running Locally

1. **Clone and install dependencies:**
   ```bash
   git clone <repository-url>
   cd arkheia
   go mod download
   ```

2. **Start the application:**
   ```bash
   go run *.go
   ```

3. **Access the application:**
   Open http://localhost:8080 in your browser

### Using Docker

1. **Build and run:**
   ```bash
   docker build -t arkheia .
   docker run -p 8080:8080 arkheia
   ```

2. **Or use Docker Compose:**
   ```bash
   docker-compose up
   ```

### Environment Variables

- `PORT`: Server port (default: 8080)
- `OPENAI_API_KEY`: OpenAI API key for embeddings (optional)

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
├── main.go              # HTTP server and handlers
├── chroma.go            # chromem-go vector database integration
├── docker-compose.yml   # Container orchestration
├── Dockerfile           # Container build instructions
└── TESTING.md           # Testing and deployment guide
```

### Dependencies
```bash
go get github.com/philippgille/chromem-go@v0.1.0  # Embedded vector database
go get github.com/asticode/go-astisub             # SRT/VTT parsing
go get github.com/gorilla/mux                     # HTTP router
```

### Development Commands
```bash
# Run application
go run *.go

# Build binary
go build -o arkheia

# Run tests
go test ./...
```
