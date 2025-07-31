# Arkheia

# Description
The goal is to transform unstructured audio transcripts into a searchable, intelligent knowledge base, making information highly accessible and actionable. This is incredibly valuable for anyone dealing with large volumes of spoken content, from researchers to content creators.

## Core Concept & User Value
The primary value proposition is intelligent knowledge retrieval from spoken content. Instead of manually sifting through hours of audio or static text, users can ask questions or search for keywords and instantly get precise, contextually rich answers with direct links back to the source audio at the exact timestamp. This saves immense time and unlocks insights previously buried in recordings.


# Transcript Search Hub - Technical Design

## Architecture Overview
```mermaid
graph TD
    A[HTMX Frontend] -->|HTTP Requests| B[Go Backend]
    B -->|Vector Operations| C[ChromaDB]
    B -->|Optional| D[LLM API]
    C -->|Embeddings| E[Embedding Model]
```

## Core Components

### 1. Frontend (HTMX)
```html
<!-- upload.html -->
<form hx-post="/upload" hx-swap="outerHTML">
  <input name="title" placeholder="Title" required>
  <input name="media_url" placeholder="Media URL" required>
  <input type="file" name="transcript" accept=".srt,.vtt" required>
  <button>Submit</button>
</form>

<!-- search.html -->
<input type="search" hx-get="/search" hx-trigger="keyup changed delay:500ms"
       hx-target="#results" placeholder="Search transcripts...">
<div id="results"></div>
```

### 2. Backend Endpoints (Go)
```go
// main.go
package main

import (
	"net/http"
	"github.com/gorilla/mux"
)

func main() {
	r := mux.NewRouter()
	r.HandleFunc("/upload", uploadHandler).Methods("POST")
	r.HandleFunc("/search", searchHandler).Methods("GET")
	http.ListenAndServe(":8080", r)
}
```

### 3. Data Model
```go
// models.go
type TranscriptChunk struct {
	ID       string
	Text     string
	Metadata map[string]interface{}
}

type Metadata struct {
	Start      float64 `json:"start"`
	End        float64 `json:"end"`
	SourceURL  string  `json:"source_url"`
	Title      string  `json:"title"`
	UploadDate string  `json:"upload_date"`
	SourceDate string  `json:"source_date,omitempty"`
}
```

## Workflow Implementation

### Upload Processing
```go
// upload_handler.go
func uploadHandler(w http.ResponseWriter, r *http.Request) {
	// Parse form data
	title := r.FormValue("title")
	mediaURL := r.FormValue("media_url")
	file, _, _ := r.FormFile("transcript")
	
	// Process transcript
	content, _ := io.ReadAll(file)
	chunks := parseTranscript(string(content))
	
	// Prepare metadata
	metadata := Metadata{
		Title:      title,
		SourceURL:  mediaURL,
		UploadDate: time.Now().Format(time.RFC3339),
		SourceDate: extractDate(string(content)),
	}
	
	// Store in ChromaDB
	chromaClient.AddChunks(prepareChunks(chunks, metadata))
}
```

### Search Handling
```go
// search_handler.go
func searchHandler(w http.ResponseWriter, r *http.Request) {
	query := r.URL.Query().Get("q")
	results := chromaClient.Search(query, 5)
	
	// Generate RAG response
	ragResponse := generateRAGResponse(query, results)
	
	// Build response HTML
	html := buildResultsHTML(ragResponse, results)
	w.Write([]byte(html))
}
```

## Key Operations

### Transcript Parsing
```go
// parser.go
func parseTranscript(content string) []Chunk {
	var chunks []Chunk
	// SRT format parsing example
	subs, _ := astisub.ReadFromSRT(strings.NewReader(content))
	for _, item := range subs.Items {
		chunks = append(chunks, Chunk{
			Text:  item.String(),
			Start: item.StartAt.Seconds(),
			End:   item.EndAt.Seconds(),
		})
	}
	return chunks
}
```

### Date Extraction
```go
// date_parser.go
func extractDate(content string) string {
	// Try various date patterns
	patterns := []string{
		`\d{4}-\d{2}-\d{2}`,                   // YYYY-MM-DD
		`(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2}, \d{4}`, // Month DD, YYYY
	}
	
	for _, pattern := range patterns {
		re := regexp.MustCompile(pattern)
		if match := re.FindString(content); match != "" {
			return match
		}
	}
	return ""
}
```

### Timestamped URL Generation
```go
// url_builder.go
func buildMediaLink(source string, start float64) string {
	switch {
	case strings.Contains(source, "youtube.com"):
		return fmt.Sprintf("%s&t=%.0fs", source, start)
	case strings.Contains(source, "vimeo.com"):
		return fmt.Sprintf("%s#t=%.0f", source, start)
	default:
		return source
	}
}
```

## Deployment Setup

### Docker Compose
```yaml
version: '3.8'
services:
  app:
    build: .
    ports:
      - "8080:8080"
    depends_on:
      - chromadb
      
  chromadb:
    image: chromadb/chroma
    ports:
      - "8000:8000"
    volumes:
      - chroma_data:/chroma/chroma
      
volumes:
  chroma_data:
```

### Go Dependencies
```bash
go get github.com/amikos-tech/chroma-go  # ChromaDB client
go get github.com/asticode/go-astisub   # SRT/VTT parsing
go get github.com/gorilla/mux           # Router
```

## Implementation Roadmap
0. **Phase 0: Basic Setup**
   - Create docker compose file
   - Create Go HTTP server with upload endpoint
   - Set up basic SQLite server
   - Build basic HTMX search interface with simple text searching (non-RAG)

1. **Phase 1: Core Infrastructure (Week 1)**
   - Set up ChromaDB with Docker
   - Implement basic transcript parsing

2. **Phase 2: Search Functionality (Week 2)**
   - Implement ChromaDB storage adapter
   - Create search endpoint with vector queries
   - Build basic HTMX search interface

3. **Phase 3: Metadata Enhancement (Week 3)**
   - Add date extraction heuristics
   - Implement timestamped media links
   - Enhance UI with result formatting

4. **Phase 4: RAG Integration (Week 4)**
   - Add LLM API integration for response enhancement
   - Implement snippet highlighting
   - Add result ranking and filtering
