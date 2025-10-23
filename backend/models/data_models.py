"""
Data models for EPUB translation tool.

This module defines all data structures used throughout the application.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set
from enum import Enum


class EntityLabel(str, Enum):
    """Named entity labels from spaCy NER."""
    
    PERSON = "PERSON"
    GPE = "GPE"
    ORG = "ORG"
    LOC = "LOC"
    WORK_OF_ART = "WORK_OF_ART"


@dataclass
class Term:
    """Represents a terminology term with its translation."""
    
    text: str
    label: EntityLabel
    translation: Optional[str] = None
    normalized: Optional[str] = None
    
    def __hash__(self):
        return hash((self.text, self.label))
    
    def __eq__(self, other):
        if not isinstance(other, Term):
            return False
        return self.text == other.text and self.label == other.label


@dataclass
class Chapter:
    """Represents a chapter in an EPUB book."""
    
    title: str
    content: str
    file_name: str
    language: str = "en"
    
    @property
    def is_empty(self) -> bool:
        """Check if chapter has no content."""
        return not self.content.strip()


@dataclass
class TranslationResult:
    """Result of a translation operation."""
    
    original: str
    translated: str
    context: Optional[str] = None
    success: bool = True
    error: Optional[str] = None


@dataclass
class TranslationProgress:
    """Tracks translation progress."""
    
    translated_chapters: List[str] = field(default_factory=list)
    last_chapter: Optional[str] = None
    total_chapters: int = 0
    failed_chapters: List[str] = field(default_factory=list)
    
    @property
    def completion_percentage(self) -> float:
        """Calculate completion percentage."""
        if self.total_chapters == 0:
            return 0.0
        return (len(self.translated_chapters) / self.total_chapters) * 100
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "translated_chapters": self.translated_chapters,
            "last_chapter": self.last_chapter,
            "total_chapters": self.total_chapters,
            "failed_chapters": self.failed_chapters,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "TranslationProgress":
        """Create from dictionary."""
        return cls(
            translated_chapters=data.get("translated_chapters", []),
            last_chapter=data.get("last_chapter"),
            total_chapters=data.get("total_chapters", 0),
            failed_chapters=data.get("failed_chapters", []),
        )


@dataclass
class GlossaryEntry:
    """Represents a glossary entry for RAG."""
    
    term: str
    translation: str
    label: str
    context: str = ""
    
    def to_display_string(self) -> str:
        """Convert to display string for RAG context."""
        return f"{self.term} → {self.translation}"
    
    def to_document_content(self) -> str:
        """Convert to document content for vector store."""
        return f"{self.term} -> {self.translation} ({self.label})"


@dataclass
class ChapterSummary:
    """Represents a summary of a chapter for context management."""
    
    chapter_index: int
    chapter_title: str
    summary: str  # Summary of this chapter
    cumulative_summary: str = ""  # Summary of all content up to this chapter
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "chapter_index": self.chapter_index,
            "chapter_title": self.chapter_title,
            "summary": self.summary,
            "cumulative_summary": self.cumulative_summary,
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "ChapterSummary":
        """Create from dictionary."""
        return cls(
            chapter_index=data.get("chapter_index", 0),
            chapter_title=data.get("chapter_title", ""),
            summary=data.get("summary", ""),
            cumulative_summary=data.get("cumulative_summary", ""),
        )


@dataclass
class TermExtractionStats:
    """Statistics from term extraction."""
    
    total_entities: int = 0
    unique_terms: int = 0
    terms_by_label: Dict[str, int] = field(default_factory=dict)
    
    def add_term(self, label: str):
        """Add a term to statistics."""
        self.unique_terms += 1
        self.terms_by_label[label] = self.terms_by_label.get(label, 0) + 1
    
    def __str__(self) -> str:
        """String representation of stats."""
        lines = [
            f"Total entities found: {self.total_entities}",
            f"Unique terms: {self.unique_terms}",
            "Terms by category:",
        ]
        for label, count in sorted(self.terms_by_label.items()):
            lines.append(f"  - {label}: {count}")
        return "\n".join(lines)
