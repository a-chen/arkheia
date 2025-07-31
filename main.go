package main

import (
	"fmt"
	"html/template"
	"io"
	"log"
	"net/http"
	"strings"
	"sync"

	"github.com/asticode/go-astisub"
	"github.com/gorilla/mux"
)

type Podcast struct {
	ID        int    `json:"id"`
	Title     string `json:"title"`
	SourceURL string `json:"source_url"`
	CreatedAt string `json:"created_at"`
	UpdatedAt string `json:"updated_at"`
}

type TranscriptChunk struct {
	ID        int     `json:"id"`
	PodcastID int     `json:"podcast_id"`
	Text      string  `json:"text"`
	Start     float64 `json:"start"`
	End       float64 `json:"end"`
	CreatedAt string  `json:"created_at"`

	// Joined fields for display
	Title     string `json:"title,omitempty"`
	SourceURL string `json:"source_url,omitempty"`
}

// In-memory storage for podcasts
var (
	podcasts     = make(map[int]Podcast)
	podcastMutex = sync.RWMutex{}
	nextID       = 1
)

func main() {
	// Initialize chromem-go
	if err := initChromaDB(); err != nil {
		log.Fatal("chromem-go initialization failed:", err)
	}

	r := mux.NewRouter()

	// Serve static files
	r.PathPrefix("/static/").Handler(http.StripPrefix("/static/", http.FileServer(http.Dir("./static/"))))

	// Routes
	r.HandleFunc("/", homeHandler).Methods("GET")
	r.HandleFunc("/upload", uploadHandler).Methods("POST")
	r.HandleFunc("/search", searchHandler).Methods("GET")
	r.HandleFunc("/podcasts", listPodcastsHandler).Methods("GET")
	r.HandleFunc("/podcasts/{id}/title", updatePodcastTitleHandler).Methods("PUT")

	fmt.Println("Server starting on :8080")
	log.Fatal(http.ListenAndServe(":8080", r))
}

func createOrGetPodcast(title, sourceURL string) int {
	podcastMutex.Lock()
	defer podcastMutex.Unlock()

	// Look for existing podcast
	for _, podcast := range podcasts {
		if podcast.Title == title && podcast.SourceURL == sourceURL {
			return podcast.ID
		}
	}

	// Create new podcast
	podcast := Podcast{
		ID:        nextID,
		Title:     title,
		SourceURL: sourceURL,
		CreatedAt: "now", // Simple timestamp
		UpdatedAt: "now",
	}
	podcasts[nextID] = podcast
	id := nextID
	nextID++
	return id
}

func homeHandler(w http.ResponseWriter, r *http.Request) {
	tmpl := `
<!DOCTYPE html>
<html>
<head>
    <title>Arkheia - Transcript Search</title>
    <script src="https://unpkg.com/htmx.org@1.9.6"></script>
    <style>
        body { font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }
        .form-group { margin-bottom: 15px; }
        label { display: block; margin-bottom: 5px; font-weight: bold; }
        input, textarea { width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 4px; }
        button { background: #007bff; color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; }
        button:hover { background: #0056b3; }
        .search-box { margin: 20px 0; }
        .result { border: 1px solid #eee; padding: 15px; margin: 10px 0; border-radius: 4px; }
        .result-meta { color: #666; font-size: 0.9em; margin-bottom: 10px; }
        .result-text { margin: 10px 0; }
        .timestamp { color: #007bff; text-decoration: none; }
    </style>
</head>
<body>
    <h1>Arkheia - Transcript Search Hub</h1>
    <p><a href="/podcasts">Manage Podcasts</a></p>
    
    <h2>Upload Transcript</h2>
    <form hx-post="/upload" hx-swap="outerHTML" enctype="multipart/form-data">
        <div class="form-group">
            <label for="title">Title:</label>
            <input type="text" name="title" id="title" required>
        </div>
        <div class="form-group">
            <label for="media_url">Media URL:</label>
            <input type="url" name="media_url" id="media_url" required>
        </div>
        <div class="form-group">
            <label for="transcript">Transcript File (SRT/VTT):</label>
            <input type="file" name="transcript" id="transcript" accept=".srt,.vtt" required>
        </div>
        <button type="submit">Upload</button>
    </form>
    
    <h2>Search Transcripts</h2>
    <div class="search-box">
        <input type="search" 
               hx-get="/search" 
               hx-trigger="keyup changed delay:300ms" 
               hx-target="#results" 
               placeholder="Search transcripts..."
               name="q">
    </div>
    
    <div id="results"></div>
</body>
</html>
`

	t, _ := template.New("home").Parse(tmpl)
	t.Execute(w, nil)
}

func uploadHandler(w http.ResponseWriter, r *http.Request) {
	// Parse form data
	err := r.ParseMultipartForm(10 << 20) // 10 MB limit
	if err != nil {
		http.Error(w, "Failed to parse form", http.StatusBadRequest)
		return
	}

	title := r.FormValue("title")
	mediaURL := r.FormValue("media_url")

	file, _, err := r.FormFile("transcript")
	if err != nil {
		http.Error(w, "Failed to get file", http.StatusBadRequest)
		return
	}
	defer file.Close()

	// Read file content
	content, err := io.ReadAll(file)
	if err != nil {
		http.Error(w, "Failed to read file", http.StatusInternalServerError)
		return
	}

	// Parse transcript
	chunks, err := parseTranscript(string(content))
	if err != nil {
		http.Error(w, "Failed to parse transcript: "+err.Error(), http.StatusBadRequest)
		return
	}

	// Get or create podcast entry
	podcastID := createOrGetPodcast(title, mediaURL)

	// Prepare chunks with IDs for chromem-go
	var chunksWithIDs []TranscriptChunk
	for i, chunk := range chunks {
		chunk.ID = i + 1 // Simple sequential ID
		chunk.PodcastID = podcastID
		chunksWithIDs = append(chunksWithIDs, chunk)
	}

	// Add chunks to chromem-go
	if transcriptCollection != nil {
		err = addTranscriptChunksToChroma(chunksWithIDs, podcastID, title, mediaURL)
		if err != nil {
			http.Error(w, "Failed to add chunks to chromem-go: "+err.Error(), http.StatusInternalServerError)
			return
		}
		log.Printf("Successfully added %d chunks to chromem-go", len(chunksWithIDs))
	} else {
		http.Error(w, "chromem-go not available", http.StatusInternalServerError)
		return
	}

	// Return success message
	successMsg := fmt.Sprintf(`
		<div style="color: green; padding: 15px; border: 1px solid green; border-radius: 4px; margin: 10px 0;">
			Successfully uploaded "%s" with %d transcript chunks.
		</div>
		<form hx-post="/upload" hx-swap="outerHTML" enctype="multipart/form-data">
			<div class="form-group">
				<label for="title">Title:</label>
				<input type="text" name="title" id="title" required>
			</div>
			<div class="form-group">
				<label for="media_url">Media URL:</label>
				<input type="url" name="media_url" id="media_url" required>
			</div>
			<div class="form-group">
				<label for="transcript">Transcript File (SRT/VTT):</label>
				<input type="file" name="transcript" id="transcript" accept=".srt,.vtt" required>
			</div>
			<button type="submit">Upload</button>
		</form>
	`, title, len(chunks))

	w.Header().Set("Content-Type", "text/html")
	w.Write([]byte(successMsg))
}

func searchHandler(w http.ResponseWriter, r *http.Request) {
	query := r.URL.Query().Get("q")
	if query == "" {
		w.Write([]byte(""))
		return
	}

	var html strings.Builder

	// Use chromem-go for semantic search
	if transcriptCollection == nil {
		http.Error(w, "Search not available", http.StatusInternalServerError)
		return
	}

	chromaResults, err := searchTranscriptsInChroma(query, 10)
	if err != nil {
		log.Printf("chromem-go search failed: %v", err)
		html.WriteString("<p>Search failed. Please try again.</p>")
	} else if len(chromaResults) == 0 {
		html.WriteString("<p>No results found.</p>")
	} else {
		// Use chromem-go results
		html.WriteString(`<div style="color: #666; font-size: 0.9em; margin-bottom: 10px;">Search results:</div>`)
		for _, result := range chromaResults {
			timestampURL := buildTimestampURL(result.SourceURL, result.StartTime)
			relevanceScore := int((1.0 - result.Distance) * 100)
			html.WriteString(fmt.Sprintf(`
				<div class="result">
					<div class="result-meta">
						<strong>%s</strong> | 
						<a href="%s" class="timestamp" target="_blank">%s</a> |
						<span style="color: #28a745;">%d%% match</span>
					</div>
					<div class="result-text">%s</div>
				</div>
			`, result.Title, timestampURL, result.Timestamp, relevanceScore, result.Text))
		}
	}

	w.Header().Set("Content-Type", "text/html")
	w.Write([]byte(html.String()))
}

func parseTranscript(content string) ([]TranscriptChunk, error) {
	var chunks []TranscriptChunk

	// Try to parse as SRT first
	subs, err := astisub.ReadFromSRT(strings.NewReader(content))
	if err != nil {
		// Try VTT format
		subs, err = astisub.ReadFromWebVTT(strings.NewReader(content))
		if err != nil {
			return nil, fmt.Errorf("failed to parse as SRT or VTT format")
		}
	}

	for _, item := range subs.Items {
		text := strings.TrimSpace(item.String())
		if text != "" {
			chunks = append(chunks, TranscriptChunk{
				Text:  text,
				Start: item.StartAt.Seconds(),
				End:   item.EndAt.Seconds(),
			})
		}
	}

	return chunks, nil
}

func buildTimestampURL(sourceURL string, startTime float64) string {
	switch {
	case strings.Contains(sourceURL, "youtube.com") || strings.Contains(sourceURL, "youtu.be"):
		return fmt.Sprintf("%s&t=%.0fs", sourceURL, startTime)
	case strings.Contains(sourceURL, "vimeo.com"):
		return fmt.Sprintf("%s#t=%.0f", sourceURL, startTime)
	default:
		return sourceURL
	}
}

func formatTime(seconds float64) string {
	mins := int(seconds) / 60
	secs := int(seconds) % 60
	return fmt.Sprintf("%d:%02d", mins, secs)
}

func listPodcastsHandler(w http.ResponseWriter, r *http.Request) {
	podcastMutex.RLock()
	defer podcastMutex.RUnlock()

	var podcastList []struct {
		Podcast
		ChunkCount int `json:"chunk_count"`
	}

	for _, podcast := range podcasts {
		// For now, we'll show chunk count as "N/A" since it's stored in chromem-go
		podcastList = append(podcastList, struct {
			Podcast
			ChunkCount int `json:"chunk_count"`
		}{
			Podcast:    podcast,
			ChunkCount: 0, // Could query chromem-go for actual count if needed
		})
	}

	tmpl := `
<!DOCTYPE html>
<html>
<head>
    <title>Podcasts Management</title>
    <script src="https://unpkg.com/htmx.org@1.9.6"></script>
    <style>
        body { font-family: Arial, sans-serif; max-width: 1000px; margin: 0 auto; padding: 20px; }
        table { width: 100%; border-collapse: collapse; margin: 20px 0; }
        th, td { border: 1px solid #ddd; padding: 12px; text-align: left; }
        th { background-color: #f5f5f5; }
        .edit-title { background: none; border: none; font-weight: bold; cursor: pointer; }
        .edit-title:hover { background-color: #f0f0f0; }
        .chunk-count { color: #666; font-size: 0.9em; }
    </style>
</head>
<body>
    <h1>Podcasts Management</h1>
    <a href="/">← Back to Search</a>
    
    <table>
        <thead>
            <tr>
                <th>ID</th>
                <th>Title</th>
                <th>Source URL</th>
                <th>Created</th>
                <th>Updated</th>
            </tr>
        </thead>
        <tbody>
            {{range .}}
            <tr>
                <td>{{.ID}}</td>
                <td>
                    <input type="text" class="edit-title" value="{{.Title}}" 
                           hx-put="/podcasts/{{.ID}}/title" 
                           hx-trigger="blur" 
                           hx-vals="js:{title: event.target.value}"
                           hx-swap="none">
                </td>
                <td><a href="{{.SourceURL}}" target="_blank">{{.SourceURL}}</a></td>
                <td>{{.CreatedAt}}</td>
                <td>{{.UpdatedAt}}</td>
            </tr>
            {{end}}
        </tbody>
    </table>
</body>
</html>`

	t, _ := template.New("podcasts").Parse(tmpl)
	w.Header().Set("Content-Type", "text/html")
	t.Execute(w, podcastList)
}

func updatePodcastTitleHandler(w http.ResponseWriter, r *http.Request) {
	vars := mux.Vars(r)
	idStr := vars["id"]

	newTitle := r.FormValue("title")
	if newTitle == "" {
		http.Error(w, "Title cannot be empty", http.StatusBadRequest)
		return
	}

	// Parse ID
	var id int
	fmt.Sscanf(idStr, "%d", &id)

	podcastMutex.Lock()
	defer podcastMutex.Unlock()

	if podcast, exists := podcasts[id]; exists {
		podcast.Title = newTitle
		podcast.UpdatedAt = "now"
		podcasts[id] = podcast
		w.WriteHeader(http.StatusOK)
	} else {
		http.Error(w, "Podcast not found", http.StatusNotFound)
	}
}
