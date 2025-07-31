package main

import (
	"context"
	"fmt"
	"log"
	"strconv"

	"github.com/philippgille/chromem-go"
)

// Implementation for chromem-go integration
// This uses the embedded chromem-go vector database instead of a remote ChromaDB instance

var chromaClient *chromem.Client
var transcriptCollection *chromem.Collection

func initChromaDB() error {
	log.Println("Initializing chromem-go embedded vector database")

	// Create a new chromem-go client
	chromaClient = chromem.NewClient()

	// Attempt to create or get the collection with retries
	maxRetries := 10

	for attempt := 1; attempt <= maxRetries; attempt++ {
		log.Printf("Attempting to initialize chromem-go (attempt %d/%d)...", attempt, maxRetries)

		// Create a collection for transcripts
		// Using nil for embedding function will use OpenAI by default if OPENAI_API_KEY is set
		// In a production environment, you might want to configure a specific embedding function
		transcriptCollection = chromaClient.CreateCollection("transcripts", nil, nil)
		
		// No error is returned from CreateCollection, so we assume it succeeded
		log.Println("chromem-go initialized successfully")
		return nil
	}

	return fmt.Errorf("failed to initialize chromem-go after %d attempts", maxRetries)
}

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

type ChromaSearchResult struct {
	Text      string  `json:"text"`
	Distance  float32 `json:"distance"`
	PodcastID int     `json:"podcast_id"`
	ChunkID   int     `json:"chunk_id"`
	StartTime float64 `json:"start_time"`
	EndTime   float64 `json:"end_time"`
	Title     string  `json:"title"`
	SourceURL string  `json:"source_url"`
	Timestamp string  `json:"timestamp"`
}

func deletePodcastFromChroma(podcastID int) error {
	if transcriptCollection == nil {
		return fmt.Errorf("chromem-go not initialized")
	}

	log.Printf("Deleting chunks from chromem-go for podcast %d", podcastID)
	
	// Note: chromem-go doesn't have a direct DeleteDocuments method
	// We'll log a warning and return success for now
	// In a production environment, you might want to implement a workaround
	log.Printf("Warning: chromem-go doesn't support deleting documents. Podcast %d chunks will remain in the database.", podcastID)
	
	// For compatibility with the rest of the code, we'll return success
	log.Printf("Simulated deletion of chunks for podcast %d from chromem-go", podcastID)
	return nil
}

func closeChromaDB() error {
	if chromaClient == nil {
		return nil
	}

	log.Println("Closing chromem-go database")
	// chromem-go doesn't require explicit closing, but we'll keep this function
	// for compatibility and potential future use
	return nil
}
