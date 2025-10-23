"""
Configuration module for EPUB translation tool.

This module contains all configuration constants and default settings.
"""

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Set


# Get project root directory
def get_project_root() -> Path:
    """Get the project root directory."""
    current = Path(__file__).parent
    # Go up from backend/config/ to project root
    return current.parent.parent


# Load configuration from JSON file
def load_config_from_json(config_path: Optional[str] = None) -> dict:
    """Load configuration from JSON file.
    
    Args:
        config_path: Path to the configuration JSON file
        
    Returns:
        Dictionary containing configuration values
    """
    project_root = get_project_root()
    
    # Try to load from config.json first, fallback to config.json.example
    if config_path:
        paths_to_try = [project_root / config_path]
    else:
        paths_to_try = [
            project_root / "config.json",
            project_root / "config.json.example"
        ]
    
    for path in paths_to_try:
        if path.exists():
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Warning: Failed to load config from {path}: {e}")
    
    # Return empty dict if no config file found
    return {}


# Load user configuration
_user_config = load_config_from_json()


# Default spaCy models for different languages
SPACY_MODELS = {
    "en": "en_core_web_sm",
    "zh": "zh_core_web_sm",
}

# Entity types to extract (spaCy NER labels)
DEFAULT_ENTITY_LABELS: Set[str] = {
    "PERSON",      # Person names
    "GPE",         # Geopolitical entities (countries, cities)
    "ORG",         # Organizations
    "LOC",         # Locations
    "WORK_OF_ART", # Titles of books, songs, etc.
}

# Translation settings (load from JSON config or use defaults)
DEFAULT_LLM_MODEL = _user_config.get("llm_model", "qwen-flash")
DEFAULT_EMBEDDING_MODEL = _user_config.get("embedding_model", "text-embedding-v4")
DEFAULT_TARGET_LANGUAGE = _user_config.get("target_language", "中文")
DEFAULT_BATCH_SIZE = _user_config.get("batch_size", 20)
DEFAULT_TEMPERATURE = _user_config.get("temperature", 0.3)
DEFAULT_API_KEY = _user_config.get("api_key", "")
DEFAULT_BASE_URL = _user_config.get("base_url", "")

# RAG settings
DEFAULT_RAG_TOP_K = _user_config.get("rag_top_k", 10)
DEFAULT_CHROMA_DIR = _user_config.get("chroma_dir", "./chroma_db")

# Data directory settings
DEFAULT_DATA_DIR = _user_config.get("data_dir", "./data")

# Progress tracking
DEFAULT_PROGRESS_FILE = "translation_progress.json"


def get_book_data_dir(book_id: str, data_dir: str = DEFAULT_DATA_DIR) -> dict:
    """Get all data paths for a specific book.
    
    Args:
        book_id: Book identifier
        data_dir: Base data directory
        
    Returns:
        Dictionary containing all data paths for the book
    """
    from pathlib import Path
    
    book_dir = Path(data_dir) / book_id
    
    return {
        "base_dir": str(book_dir),
        "chroma_dir": str(book_dir / "chroma_db"),
        "cache_dir": str(book_dir / "translation_cache"),
        "progress_file": str(book_dir / "progress.json"),
        "context_file": str(book_dir / "context.json"),
    }

# CSV column names
CSV_COLUMNS = {
    "label": "label",
    "term": "term",
    "translation": "translation",
}


@dataclass
class LLMConfig:
    """Configuration for LLM API."""
    
    model: str = DEFAULT_LLM_MODEL
    api_key: Optional[str] = DEFAULT_API_KEY
    base_url: Optional[str] = DEFAULT_BASE_URL
    temperature: float = DEFAULT_TEMPERATURE
    
    def to_kwargs(self) -> dict:
        """Convert to kwargs for LLM initialization."""
        kwargs = {"model": self.model, "temperature": self.temperature}
        if self.api_key:
            kwargs["api_key"] = self.api_key
        if self.base_url:
            kwargs["base_url"] = self.base_url
        return kwargs


@dataclass
class EmbeddingConfig:
    """Configuration for embedding model."""
    
    model: Optional[str] = DEFAULT_EMBEDDING_MODEL
    api_key: Optional[str] = DEFAULT_API_KEY
    base_url: Optional[str] = DEFAULT_BASE_URL
    
    def to_kwargs(self) -> dict:
        """Convert to kwargs for embedding initialization."""
        kwargs = {}
        if self.model:
            kwargs["model"] = self.model
        if self.api_key:
            kwargs["api_key"] = self.api_key
        if self.base_url:
            kwargs["base_url"] = self.base_url
        return kwargs


@dataclass
class TranslationConfig:
    """Configuration for translation process."""
    
    target_language: str = DEFAULT_TARGET_LANGUAGE
    batch_size: int = DEFAULT_BATCH_SIZE
    progress_file: str = DEFAULT_PROGRESS_FILE
    chroma_dir: str = DEFAULT_CHROMA_DIR
    rag_top_k: int = DEFAULT_RAG_TOP_K
    debug_rag: bool = False  # Enable RAG retrieval debugging
    cache_dir: Optional[str] = None  # Translation cache directory
    context_file: Optional[str] = None  # Context file path


@dataclass
class TermExtractionConfig:
    """Configuration for term extraction."""
    
    spacy_model: str = SPACY_MODELS["en"]
    entity_labels: Set[str] = field(default_factory=lambda: DEFAULT_ENTITY_LABELS.copy())
