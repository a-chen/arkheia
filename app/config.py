from pydantic_settings import BaseSettings
from typing import Literal
import os

class Settings(BaseSettings):
    # LLM Provider Configuration
    llm_provider: Literal["openai", "anthropic", "gemini", "groq", "ollama"] = "openai"
    
    # OpenAI
    openai_api_key: str = ""
    openai_model: str = "gpt-4"
    
    # Anthropic
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-3-sonnet-20240229"
    
    # Google Gemini
    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-pro"
    
    # Groq
    groq_api_key: str = ""
    groq_model: str = "llama3-70b-8192"
    
    # Ollama
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"
    
    # Embedding Configuration
    embedding_provider: Literal["openai", "ollama", "local"] = "local"
    openai_embedding_model: str = "text-embedding-3-small"
    ollama_embedding_model: str = "nomic-embed-text"
    
    # Vector Database
    chroma_mode: Literal["local", "server"] = "local"
    chroma_path: str = "./data/chroma"
    chroma_host: str = "localhost"
    chroma_port: int = 8000
    chroma_collection_name: str = "transcripts"
    
    # Server Configuration
    port: int = 8080
    host: str = "0.0.0.0"
    
    # Upload Configuration
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    
    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False
    }


settings = Settings()
