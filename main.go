package main

import (
	"context"
	"fmt"
	"log"
	"runtime"

	"github.com/joho/godotenv"
	"github.com/philippgille/chromem-go"
)

func main() {
	// Load environment variables from .env file
	if err := godotenv.Load(); err != nil {
		log.Printf("Warning: Error loading .env file: %v", err)
	}
	
	ctx := context.Background()

	db := chromem.NewDB()

	// Passing nil as embedding function leads to OpenAI being used and requires
	// "OPENAI_API_KEY" env var to be set. Other providers are supported as well.
	// For example pass `chromem.NewEmbeddingFuncOllama(...)` to use Ollama.
	collection, err := db.CreateCollection("knowledge-base", nil, nil)
	if err != nil {
		panic(err)
	}

	err = collection.AddDocuments(ctx, []chromem.Document{
		{
			ID:      "1",
			Content: "The sky is blue because of Rayleigh scattering.",
		},
		{
			ID:      "2",
			Content: "Leaves are green because chlorophyll absorbs red and blue light.",
		},
	}, runtime.NumCPU())
	if err != nil {
		panic(err)
	}

	res, err := collection.Query(ctx, "Why is the sky blue?", 1, nil, nil)
	if err != nil {
		panic(err)
	}

	fmt.Printf("ID: %v\nSimilarity: %v\nContent: %v\n", res[0].ID, res[0].Similarity, res[0].Content)

	/* Output:
	ID: 1
	Similarity: 0.6833369
	Content: The sky is blue because of Rayleigh scattering.
	*/
}
