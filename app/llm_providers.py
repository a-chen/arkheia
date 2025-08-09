from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from pydantic_ai import Agent
from pydantic_ai.models import Model
import httpx
from .config import settings


class SearchResult(BaseModel):
    text: str
    similarity_score: float
    metadata: Dict[str, Any]


class RAGResponse(BaseModel):
    answer: str
    sources: List[SearchResult]
    confidence: float


class LLMProvider(ABC):
    @abstractmethod
    def get_model(self) -> Model:
        pass
    
    @abstractmethod
    def create_rag_agent(self) -> Agent:
        pass


class OpenAIProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = "gpt-4"):
        self.api_key = api_key
        self.model = model
    
    def get_model(self) -> Model:
        from pydantic_ai.models.openai import OpenAIModel
        return OpenAIModel(
            model_name=self.model,
            api_key=self.api_key
        )
    
    def create_rag_agent(self) -> Agent:
        return Agent(
            model=self.get_model(),
            system_prompt="""You are an AI assistant that helps users search through audio transcript content.
            
When provided with search results from transcripts, analyze the content and provide helpful, accurate responses.
Always cite your sources by referencing the timestamp and source information when available.
If the search results don't contain enough information to answer the question, say so clearly."""
        )


class AnthropicProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = "claude-3-sonnet-20240229"):
        self.api_key = api_key
        self.model = model
    
    def get_model(self) -> Model:
        from pydantic_ai.models.anthropic import AnthropicModel
        return AnthropicModel(
            model_name=self.model,
            api_key=self.api_key
        )
    
    def create_rag_agent(self) -> Agent:
        return Agent(
            model=self.get_model(),
            system_prompt="""You are an AI assistant that helps users search through audio transcript content.
            
When provided with search results from transcripts, analyze the content and provide helpful, accurate responses.
Always cite your sources by referencing the timestamp and source information when available.
If the search results don't contain enough information to answer the question, say so clearly."""
        )


class GeminiProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = "gemini-1.5-pro"):
        self.api_key = api_key
        self.model = model
    
    def get_model(self) -> Model:
        from pydantic_ai.models.gemini import GeminiModel
        return GeminiModel(
            model_name=self.model,
            api_key=self.api_key
        )
    
    def create_rag_agent(self) -> Agent:
        return Agent(
            model=self.get_model(),
            system_prompt="""You are an AI assistant that helps users search through audio transcript content.
            
When provided with search results from transcripts, analyze the content and provide helpful, accurate responses.
Always cite your sources by referencing the timestamp and source information when available.
If the search results don't contain enough information to answer the question, say so clearly."""
        )


class GroqProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = "llama3-70b-8192"):
        self.api_key = api_key
        self.model = model
    
    def get_model(self) -> Model:
        from pydantic_ai.models.groq import GroqModel
        return GroqModel(
            model_name=self.model,
            api_key=self.api_key
        )
    
    def create_rag_agent(self) -> Agent:
        return Agent(
            model=self.get_model(),
            system_prompt="""You are an AI assistant that helps users search through audio transcript content.
            
When provided with search results from transcripts, analyze the content and provide helpful, accurate responses.
Always cite your sources by referencing the timestamp and source information when available.
If the search results don't contain enough information to answer the question, say so clearly."""
        )


class OllamaProvider(LLMProvider):
    def __init__(self, host: str = "http://localhost:11434", model: str = "llama3.1"):
        self.host = host
        self.model = model
    
    def get_model(self) -> Model:
        from pydantic_ai.models.ollama import OllamaModel
        return OllamaModel(
            model_name=self.model,
            base_url=self.host
        )
    
    def create_rag_agent(self) -> Agent:
        return Agent(
            model=self.get_model(),
            system_prompt="""You are an AI assistant that helps users search through audio transcript content.
            
When provided with search results from transcripts, analyze the content and provide helpful, accurate responses.
Always cite your sources by referencing the timestamp and source information when available.
If the search results don't contain enough information to answer the question, say so clearly."""
        )


class LLMManager:
    def __init__(self):
        self._provider: Optional[LLMProvider] = None
        self._agent: Optional[Agent] = None
        self._initialize_provider()
    
    def _initialize_provider(self):
        if settings.llm_provider == "openai" and settings.openai_api_key:
            self._provider = OpenAIProvider(settings.openai_api_key, settings.openai_model)
        elif settings.llm_provider == "anthropic" and settings.anthropic_api_key:
            self._provider = AnthropicProvider(settings.anthropic_api_key, settings.anthropic_model)
        elif settings.llm_provider == "gemini" and settings.gemini_api_key:
            self._provider = GeminiProvider(settings.gemini_api_key, settings.gemini_model)
        elif settings.llm_provider == "groq" and settings.groq_api_key:
            self._provider = GroqProvider(settings.groq_api_key, settings.groq_model)
        elif settings.llm_provider == "ollama":
            self._provider = OllamaProvider(settings.ollama_host, settings.ollama_model)
        else:
            raise ValueError(f"No valid configuration found for provider: {settings.llm_provider}")
        
        self._agent = self._provider.create_rag_agent()
    
    async def generate_response(self, query: str, search_results: List[SearchResult]) -> RAGResponse:
        if not self._agent:
            raise RuntimeError("LLM agent not initialized")
        
        context = self._format_search_results(search_results)
        prompt = f"""Based on the following search results from audio transcripts, please answer this question: {query}

Search Results:
{context}

Please provide a helpful response based on the available information."""
        
        result = await self._agent.run(prompt)
        
        return RAGResponse(
            answer=result.data,
            sources=search_results,
            confidence=0.8  # Could be enhanced with actual confidence scoring
        )
    
    def _format_search_results(self, results: List[SearchResult]) -> str:
        formatted = []
        for i, result in enumerate(results, 1):
            metadata = result.metadata
            timestamp = metadata.get('timestamp', 'Unknown time')
            title = metadata.get('title', 'Unknown source')
            source_url = metadata.get('source_url', '')
            
            formatted.append(f"""
Result {i}:
Title: {title}
Timestamp: {timestamp}
Source: {source_url}
Similarity: {result.similarity_score:.3f}
Content: {result.text}
""")
        
        return "\n".join(formatted)
    
    def switch_provider(self, provider_name: str) -> bool:
        original_provider = settings.llm_provider
        settings.llm_provider = provider_name
        
        try:
            self._initialize_provider()
            return True
        except ValueError:
            settings.llm_provider = original_provider
            self._initialize_provider()
            return False


# Global instance
llm_manager = LLMManager()