package main

import (
	"database/sql"
	"fmt"
	"html/template"
	"io"
	"log"
	"net/http"
	"os"
	"path/filepath"
	"strings"

	"github.com/asticode/go-astisub"
	"github.com/gorilla/mux"
	_ "github.com/mattn/go-sqlite3"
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

var db *sql.DB

func main() {
	var err error

	// Initialize database
	dbPath := os.Getenv("DATABASE_PATH")
	if dbPath == "" {
		dbPath = "./data/arkheia.db"
	}

	// Create data directory if it doesn't exist
	if err := os.MkdirAll(filepath.Dir(dbPath), 0755); err != nil {
		log.Fatal("Failed to create data directory:", err)
	}

	db, err = sql.Open("sqlite3", dbPath)
	if err != nil {
		log.Fatal("Failed to open database:", err)
	}
	defer db.Close()

	// Create tables
	if err := createTables(); err != nil {
		log.Fatal("Failed to create tables:", err)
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

func createTables() error {
	query := `
	CREATE TABLE IF NOT EXISTS podcasts (
		id INTEGER PRIMARY KEY AUTOINCREMENT,
		title TEXT NOT NULL UNIQUE,
		source_url TEXT NOT NULL,
		created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
		updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
	);

	CREATE TABLE IF NOT EXISTS transcript_chunks (
		id INTEGER PRIMARY KEY AUTOINCREMENT,
		podcast_id INTEGER NOT NULL,
		text TEXT NOT NULL,
		start_time REAL NOT NULL,
		end_time REAL NOT NULL,
		created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
		FOREIGN KEY (podcast_id) REFERENCES podcasts(id) ON DELETE CASCADE
	);

	CREATE INDEX IF NOT EXISTS idx_transcript_chunks_text ON transcript_chunks(text);
	CREATE INDEX IF NOT EXISTS idx_transcript_chunks_podcast_id ON transcript_chunks(podcast_id);
	CREATE INDEX IF NOT EXISTS idx_transcript_chunks_time ON transcript_chunks(start_time, end_time);
	CREATE INDEX IF NOT EXISTS idx_podcasts_title ON podcasts(title);

	CREATE TRIGGER IF NOT EXISTS update_podcast_timestamp 
		AFTER UPDATE ON podcasts
		FOR EACH ROW 
	BEGIN
		UPDATE podcasts SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
	END;
	`

	_, err := db.Exec(query)
	return err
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
	var podcastID int
	err = db.QueryRow(`
		SELECT id FROM podcasts WHERE title = ? AND source_url = ?
	`, title, mediaURL).Scan(&podcastID)
	
	if err == sql.ErrNoRows {
		// Create new podcast
		result, err := db.Exec(`
			INSERT INTO podcasts (title, source_url) VALUES (?, ?)
		`, title, mediaURL)
		if err != nil {
			http.Error(w, "Failed to create podcast entry", http.StatusInternalServerError)
			return
		}
		podcastID64, _ := result.LastInsertId()
		podcastID = int(podcastID64)
	} else if err != nil {
		http.Error(w, "Database error", http.StatusInternalServerError)
		return
	}

	// Store transcript chunks
	for _, chunk := range chunks {
		_, err := db.Exec(`
			INSERT INTO transcript_chunks (podcast_id, text, start_time, end_time)
			VALUES (?, ?, ?, ?)
		`, podcastID, chunk.Text, chunk.Start, chunk.End)

		if err != nil {
			log.Printf("Failed to insert chunk: %v", err)
		}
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

	// Search across normalized tables with JOIN
	rows, err := db.Query(`
		SELECT tc.id, tc.podcast_id, tc.text, tc.start_time, tc.end_time, tc.created_at,
		       p.title, p.source_url
		FROM transcript_chunks tc
		JOIN podcasts p ON tc.podcast_id = p.id
		WHERE tc.text LIKE ? OR p.title LIKE ?
		ORDER BY tc.created_at DESC
		LIMIT 10
	`, "%"+query+"%", "%"+query+"%")

	if err != nil {
		http.Error(w, "Search failed", http.StatusInternalServerError)
		return
	}
	defer rows.Close()

	var results []TranscriptChunk
	for rows.Next() {
		var chunk TranscriptChunk
		err := rows.Scan(&chunk.ID, &chunk.PodcastID, &chunk.Text, &chunk.Start, &chunk.End, &chunk.CreatedAt,
			&chunk.Title, &chunk.SourceURL)
		if err != nil {
			continue
		}
		results = append(results, chunk)
	}

	// Build HTML response
	var html strings.Builder
	if len(results) == 0 {
		html.WriteString("<p>No results found.</p>")
	} else {
		for _, result := range results {
			timestampURL := buildTimestampURL(result.SourceURL, result.Start)
			html.WriteString(fmt.Sprintf(`
				<div class="result">
					<div class="result-meta">
						<strong>%s</strong> | 
						<a href="%s" class="timestamp" target="_blank">%s</a>
					</div>
					<div class="result-text">%s</div>
				</div>
			`, result.Title, timestampURL, formatTime(result.Start), result.Text))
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
	rows, err := db.Query(`
		SELECT p.id, p.title, p.source_url, p.created_at, p.updated_at,
		       COUNT(tc.id) as chunk_count
		FROM podcasts p
		LEFT JOIN transcript_chunks tc ON p.id = tc.podcast_id
		GROUP BY p.id, p.title, p.source_url, p.created_at, p.updated_at
		ORDER BY p.updated_at DESC
	`)
	if err != nil {
		http.Error(w, "Failed to fetch podcasts", http.StatusInternalServerError)
		return
	}
	defer rows.Close()

	var podcasts []struct {
		Podcast
		ChunkCount int `json:"chunk_count"`
	}

	for rows.Next() {
		var p struct {
			Podcast
			ChunkCount int `json:"chunk_count"`
		}
		err := rows.Scan(&p.ID, &p.Title, &p.SourceURL, &p.CreatedAt, &p.UpdatedAt, &p.ChunkCount)
		if err != nil {
			continue
		}
		podcasts = append(podcasts, p)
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
                <th>Chunks</th>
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
                <td class="chunk-count">{{.ChunkCount}}</td>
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
	t.Execute(w, podcasts)
}

func updatePodcastTitleHandler(w http.ResponseWriter, r *http.Request) {
	vars := mux.Vars(r)
	id := vars["id"]
	
	newTitle := r.FormValue("title")
	if newTitle == "" {
		http.Error(w, "Title cannot be empty", http.StatusBadRequest)
		return
	}

	_, err := db.Exec(`UPDATE podcasts SET title = ? WHERE id = ?`, newTitle, id)
	if err != nil {
		http.Error(w, "Failed to update title", http.StatusInternalServerError)
		return
	}

	w.WriteHeader(http.StatusOK)
}
