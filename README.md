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
    B -->|Vector Operations| C[chromem-go]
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
	
	// Store in chromem-go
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
services:
  arkheia:
    build: .
    ports:
      - "8080:8080"
    # No need for ChromaDB host environment variable or dependency
    # since chromem-go is embedded in the application
    
# No need for ChromaDB service since chromem-go is embedded
```

### Go Dependencies
```bash
go get github.com/philippgille/chromem-go@v0.1.0  # Embedded vector database with Chroma-like interface
go get github.com/asticode/go-astisub   # SRT/VTT parsing
go get github.com/gorilla/mux           # Router
```

### chromem-go Integration
```go
// Initialize chromem-go client
func initChromaDB() error {
    log.Println("Initializing chromem-go embedded vector database")

    // Create a new chromem-go client
    chromaClient = chromem.NewClient()

    // Create a collection for transcripts
    // Using nil for embedding function will use OpenAI by default if OPENAI_API_KEY is set
    // In a production environment, you might want to configure a specific embedding function
    transcriptCollection = chromaClient.CreateCollection("transcripts", nil, nil)
    
    log.Println("chromem-go initialized successfully")
    return nil
}

// Add transcript chunks to chromem-go
func addTranscriptChunksToChroma(chunks []TranscriptChunk, podcastID int, title, sourceURL string) error {
    if transcriptCollection == nil {
        return fmt.Errorf("chromem-go not initialized")
    }

    log.Printf("Adding %d chunks to chromem-go for podcast %d", len(chunks), podcastID)
    
    // Prepare arrays for Add method
    var ids []string
    var documents []string
    var metadatas []map[string]string
    
    for _, chunk := range chunks {
        // Create a unique ID for each chunk
        id := fmt.Sprintf("podcast_%d_chunk_%d", podcastID, chunk.ID)
        
        // Create metadata for the chunk (as string values)
        metadata := map[string]string{
            "podcast_id": strconv.Itoa(podcastID),
            "chunk_id":   strconv.Itoa(chunk.ID),
            "start_time": strconv.FormatFloat(chunk.Start, 'f', -1, 64),
            "end_time":   strconv.FormatFloat(chunk.End, 'f', -1, 64),
            "title":      title,
            "source_url": sourceURL,
            "timestamp":  formatTime(chunk.Start),
        }
        
        // Add to arrays
        ids = append(ids, id)
        documents = append(documents, chunk.Text)
        metadatas = append(metadatas, metadata)
    }
    
    // Add documents to the collection
    ctx := context.Background()
    err := transcriptCollection.Add(ctx, ids, nil, metadatas, documents)
    if err != nil {
        return fmt.Errorf("failed to add documents to chromem-go: %w", err)
    }
    
    log.Printf("Successfully added %d chunks to chromem-go", len(chunks))
    return nil
}

// Search transcripts in chromem-go
func searchTranscriptsInChroma(query string, limit int) ([]ChromaSearchResult, error) {
    if transcriptCollection == nil {
        return nil, fmt.Errorf("chromem-go not initialized")
    }

    log.Printf("Searching chromem-go for '%s' with limit %d", query, limit)
    
    // Query the collection
    ctx := context.Background()
    results, err := transcriptCollection.Query(ctx, query, limit, nil, nil)
    if err != nil {
        return nil, fmt.Errorf("failed to query chromem-go: %w", err)
    }
    
    // Convert results to ChromaSearchResult
    var searchResults []ChromaSearchResult
    for _, result := range results {
        // Extract metadata (all values are strings in chromem-go)
        podcastIDStr, ok := result.Metadata["podcast_id"]
        if !ok {
            continue // Skip if podcast_id is missing
        }
        podcastID, err := strconv.Atoi(podcastIDStr)
        if err != nil {
            log.Printf("Error converting podcast_id to int: %v", err)
            continue
        }
        
        chunkIDStr, ok := result.Metadata["chunk_id"]
        if !ok {
            continue // Skip if chunk_id is missing
        }
        chunkID, err := strconv.Atoi(chunkIDStr)
        if err != nil {
            log.Printf("Error converting chunk_id to int: %v", err)
            continue
        }
        
        startTimeStr, ok := result.Metadata["start_time"]
        if !ok {
            continue // Skip if start_time is missing
        }
        startTime, err := strconv.ParseFloat(startTimeStr, 64)
        if err != nil {
            log.Printf("Error converting start_time to float: %v", err)
            continue
        }
        
        endTimeStr, ok := result.Metadata["end_time"]
        if !ok {
            continue // Skip if end_time is missing
        }
        endTime, err := strconv.ParseFloat(endTimeStr, 64)
        if err != nil {
            log.Printf("Error converting end_time to float: %v", err)
            continue
        }
        
        title, _ := result.Metadata["title"]
        sourceURL, _ := result.Metadata["source_url"]
        timestamp, _ := result.Metadata["timestamp"]
        
        // Create the search result
        searchResults = append(searchResults, ChromaSearchResult{
            Text:      result.Document,
            Distance:  float32(1.0 - result.Similarity), // Convert similarity to distance
            PodcastID: podcastID,
            ChunkID:   chunkID,
            StartTime: startTime,
            EndTime:   endTime,
            Title:     title,
            SourceURL: sourceURL,
            Timestamp: timestamp,
        })
    }
    
    return searchResults, nil
}
```

## Implementation Roadmap

**Phase 0: Foundation & Basic UI**
- Docker Compose setup (app only, no external dependencies)
- Go HTTP server with static file serving
- Basic HTML templates (upload form, search interface)
- Simple file upload endpoint (store files locally)
- Basic text search (no vectors yet)

**Phase 1: Core Data Pipeline**
- Transcript parsing (SRT/VTT → chunks with timestamps)
- chromem-go integration and storage
- Date extraction from transcript content
- Basic metadata management

**Phase 2: Vector Search**
- chromem-go vector search implementation  
- HTMX-powered search interface
- Result formatting with timestamps
- Timestamped media URL generation

**Phase 3: Enhanced Features**
- RAG integration with LLM API
- Advanced search filters and ranking
- UI improvements and error handling
- Basic testing suite

**Phase 4: Production Readiness**
- Performance optimization
- Comprehensive error handling
- Deployment configuration
- Documentation and user guides
