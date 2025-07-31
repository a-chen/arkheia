-- Normalized schema for Arkheia transcript search

-- Podcasts/Media table - stores unique podcast information
CREATE TABLE IF NOT EXISTS podcasts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL UNIQUE,
    source_url TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Transcript chunks table - references podcast by ID
CREATE TABLE IF NOT EXISTS transcript_chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    podcast_id INTEGER NOT NULL,
    text TEXT NOT NULL,
    start_time REAL NOT NULL,
    end_time REAL NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (podcast_id) REFERENCES podcasts(id) ON DELETE CASCADE
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_transcript_chunks_text ON transcript_chunks(text);
CREATE INDEX IF NOT EXISTS idx_transcript_chunks_podcast_id ON transcript_chunks(podcast_id);
CREATE INDEX IF NOT EXISTS idx_transcript_chunks_time ON transcript_chunks(start_time, end_time);
CREATE INDEX IF NOT EXISTS idx_podcasts_title ON podcasts(title);

-- Trigger to update updated_at timestamp
CREATE TRIGGER IF NOT EXISTS update_podcast_timestamp 
    AFTER UPDATE ON podcasts
    FOR EACH ROW 
BEGIN
    UPDATE podcasts SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;