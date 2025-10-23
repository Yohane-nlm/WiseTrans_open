"""
AI EPUB Translation Tool

A professional tool for translating EPUB ebooks using AI and RAG technology.

Main modules:
- config: Configuration classes
- models: Data models
- utils: Utility functions
- term_extractor: Term extraction from EPUB
- term_translator: Term translation using LLM
- book_translator: Book translation with RAG

CLI scripts:
- extract_terms_cli.py: Extract terms from EPUB
- translate_terms_cli.py: Translate terms using LLM
- translate_book_cli.py: Translate entire book
- translate_complete_cli.py: Complete translation pipeline
"""

__version__ = "2.0.0"
__author__ = "EPUB Translation Tool Team"

from .config import (
    LLMConfig,
    EmbeddingConfig,
    TranslationConfig,
    TermExtractionConfig,
)

from .models import (
    Term,
    Chapter,
    TranslationResult,
    TranslationProgress,
    GlossaryEntry,
    EntityLabel,
)

from .term_extractor import TermExtractor
from .term_translator import TermTranslator
from .book_translator import EPUBTranslator, RAGTranslator

__all__ = [
    # Config
    "LLMConfig",
    "EmbeddingConfig",
    "TranslationConfig",
    "TermExtractionConfig",
    # Models
    "Term",
    "Chapter",
    "TranslationResult",
    "TranslationProgress",
    "GlossaryEntry",
    "EntityLabel",
    # Main classes
    "TermExtractor",
    "TermTranslator",
    "EPUBTranslator",
    "RAGTranslator",
]
