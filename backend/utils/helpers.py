"""
Utility functions for EPUB translation tool.

This module contains common utility functions for file operations,
text processing, and other shared functionality.
"""

import csv
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from bs4 import BeautifulSoup
from ebooklib import epub

from backend.models.data_models import Term, Chapter, GlossaryEntry, TranslationProgress, EntityLabel, ChapterSummary
from backend.config.settings import CSV_COLUMNS


class FileUtils:
    """Utility functions for file operations."""
    
    @staticmethod
    def ensure_directory(path: str) -> Path:
        """Ensure directory exists, create if not."""
        dir_path = Path(path)
        dir_path.mkdir(parents=True, exist_ok=True)
        return dir_path
    
    @staticmethod
    def file_exists(path: str) -> bool:
        """Check if file exists."""
        return Path(path).exists()
    
    @staticmethod
    def get_base_name(path: str) -> str:
        """Get base name without extension."""
        return Path(path).stem
    
    @staticmethod
    def change_extension(path: str, new_ext: str) -> str:
        """Change file extension."""
        return str(Path(path).with_suffix(new_ext))
    
    @staticmethod
    def generate_book_id(source: Union[str, bytes, Path]) -> str:
        """
        Generate book_id from file content using MD5 hash.
        
        This ensures that:
        - Same file content = same book_id (idempotent)
        - Different files = different book_ids
        - Consistent with Web API implementation
        
        Args:
            source: File path (str or Path) or file content (bytes)
            
        Returns:
            32-character MD5 hash as book_id
            
        Examples:
            >>> FileUtils.generate_book_id("book.epub")
            'a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6'
            
            >>> with open("book.epub", "rb") as f:
            ...     content = f.read()
            >>> FileUtils.generate_book_id(content)
            'a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6'
        """
        if isinstance(source, (str, Path)):
            # Read file content
            with open(source, 'rb') as f:
                content = f.read()
        else:
            # Already bytes
            content = source
        
        return hashlib.md5(content).hexdigest()


class TextNormalizer:
    """Utility for normalizing text."""
    
    @staticmethod
    def normalize(text: str) -> str:
        """
        Normalize text by:
        - Converting to lowercase
        - Removing possessive 's
        - Removing punctuation
        - Normalizing whitespace
        """
        text = text.lower()
        text = re.sub(r"'s\b", "", text)
        text = re.sub(r"[\.,;:!?()\[\]{}'\"]", "", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()
    
    @staticmethod
    def is_valid_term(text: str, min_length: int = 2) -> bool:
        """Check if text is a valid term."""
        return len(text.strip()) >= min_length


class CSVHandler:
    """Handler for CSV operations."""
    
    @staticmethod
    def save_terms(terms: Dict[str, set], output_path: str) -> None:
        """
        Save terms to CSV file.
        
        Args:
            terms: Dictionary mapping label to set of terms
            output_path: Output CSV file path
        """
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([CSV_COLUMNS["label"], CSV_COLUMNS["term"]])
            
            for label, term_set in terms.items():
                for term in sorted(term_set):
                    writer.writerow([label, term])
    
    @staticmethod
    def load_terms(csv_path: str) -> List[Term]:
        """
        Load terms from CSV file.
        
        Args:
            csv_path: Input CSV file path
            
        Returns:
            List of Term objects
        """
        terms = []
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                label_str = row.get(CSV_COLUMNS["label"], "PERSON")
                try:
                    label = EntityLabel(label_str)
                except ValueError:
                    label = EntityLabel.PERSON
                
                term = Term(
                    text=row.get(CSV_COLUMNS["term"], ""),
                    label=label,
                    translation=row.get(CSV_COLUMNS["translation"])
                )
                if term.text:
                    terms.append(term)
        return terms
    
    @staticmethod
    def save_translations(terms: List[Term], output_path: str) -> None:
        """
        Save translated terms to CSV file.
        
        Args:
            terms: List of Term objects with translations
            output_path: Output CSV file path
        """
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    CSV_COLUMNS["label"],
                    CSV_COLUMNS["term"],
                    CSV_COLUMNS["translation"]
                ]
            )
            writer.writeheader()
            
            for term in terms:
                writer.writerow({
                    CSV_COLUMNS["label"]: term.label,
                    CSV_COLUMNS["term"]: term.text,
                    CSV_COLUMNS["translation"]: term.translation or term.text
                })
    
    @staticmethod
    def load_glossary(csv_path: str) -> List[GlossaryEntry]:
        """
        Load glossary entries from CSV file.
        
        Args:
            csv_path: Input CSV file path
            
        Returns:
            List of GlossaryEntry objects
        """
        entries = []
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                entry = GlossaryEntry(
                    term=row.get(CSV_COLUMNS["term"], ""),
                    translation=row.get(CSV_COLUMNS["translation"], ""),
                    label=row.get(CSV_COLUMNS["label"], "")
                )
                if entry.term and entry.translation:
                    entries.append(entry)
        return entries


class ProgressManager:
    """Manager for translation progress."""
    
    def __init__(self, progress_file: str):
        self.progress_file = progress_file
    
    def load(self) -> TranslationProgress:
        """Load progress from file."""
        if not os.path.exists(self.progress_file):
            return TranslationProgress()
        
        try:
            with open(self.progress_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return TranslationProgress.from_dict(data)
        except (json.JSONDecodeError, IOError):
            return TranslationProgress()
    
    def save(self, progress: TranslationProgress) -> None:
        """Save progress to file."""
        with open(self.progress_file, 'w', encoding='utf-8') as f:
            json.dump(progress.to_dict(), f, ensure_ascii=False, indent=2)


class ContextManager:
    """Manager for chapter summaries and context."""
    
    def __init__(self, context_file: str):
        """
        Initialize context manager.
        
        Args:
            context_file: Path to JSON file storing chapter summaries
        """
        self.context_file = context_file
        self.summaries: List[ChapterSummary] = []
        self.load()
    
    def load(self) -> None:
        """Load chapter summaries from file."""
        if not os.path.exists(self.context_file):
            self.summaries = []
            return
        
        try:
            with open(self.context_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.summaries = [
                    ChapterSummary.from_dict(item) for item in data
                ]
        except (json.JSONDecodeError, IOError):
            self.summaries = []
    
    def save(self) -> None:
        """Save chapter summaries to file."""
        with open(self.context_file, 'w', encoding='utf-8') as f:
            data = [summary.to_dict() for summary in self.summaries]
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def add_summary(self, summary: ChapterSummary) -> None:
        """
        Add a chapter summary.
        
        Args:
            summary: ChapterSummary object
        """
        self.summaries.append(summary)
        self.save()
    
    def get_previous_chapter_summary(self, chapter_index: int) -> Optional[str]:
        """
        Get the summary of the previous chapter.
        
        Args:
            chapter_index: Current chapter index
            
        Returns:
            Summary text or None if no previous chapter
        """
        if chapter_index <= 0:
            return None
        
        for summary in self.summaries:
            if summary.chapter_index == chapter_index - 1:
                return summary.summary
        
        return None
    
    def get_cumulative_summary(self, chapter_index: int) -> Optional[str]:
        """
        Get the cumulative summary up to (but not including) the current chapter.
        
        Args:
            chapter_index: Current chapter index
            
        Returns:
            Cumulative summary text or None if no previous chapters
        """
        if chapter_index <= 0:
            return None
        
        # Get the most recent cumulative summary before current chapter
        for summary in reversed(self.summaries):
            if summary.chapter_index == chapter_index - 1:
                return summary.cumulative_summary
        
        return None
    
    def has_summary(self, chapter_index: int) -> bool:
        """
        Check if summary exists for a chapter.
        
        Args:
            chapter_index: Chapter index
            
        Returns:
            True if summary exists
        """
        return any(s.chapter_index == chapter_index for s in self.summaries)


class EPUBParser:
    """Parser for EPUB files."""
    
    @staticmethod
    def extract_text(epub_path: str) -> str:
        """
        Extract all text from EPUB file.
        
        Args:
            epub_path: Path to EPUB file
            
        Returns:
            Full text content
        """
        book = epub.read_epub(epub_path)
        text_content = []
        
        for item in book.get_items():
            if item.get_type() == 9:  # ITEM_DOCUMENT
                content = item.get_content()
                soup = BeautifulSoup(content, 'html.parser')
                chapter_text = soup.get_text(separator=' ', strip=True)
                if chapter_text:
                    text_content.append(chapter_text)
        
        return "\n\n".join(text_content)
    
    @staticmethod
    def extract_chapters(epub_path: str) -> List[Chapter]:
        """
        Extract chapters from EPUB file.
        
        Args:
            epub_path: Path to EPUB file
            
        Returns:
            List of Chapter objects
        """
        book = epub.read_epub(epub_path)
        chapters = []
        
        for item in book.get_items():
            if item.get_type() == 9:  # ITEM_DOCUMENT
                content = item.get_content()
                soup = BeautifulSoup(content, 'html.parser')
                
                # Extract title
                title = item.get_name()
                h1 = soup.find('h1')
                if h1:
                    title = h1.get_text().strip()
                
                chapter = Chapter(
                    title=title,
                    content=str(soup),
                    file_name=item.get_name()
                )
                chapters.append(chapter)
        
        return chapters
    
    @staticmethod
    def get_metadata(epub_path: str) -> Dict[str, Any]:
        """
        Extract metadata from EPUB file.
        
        Args:
            epub_path: Path to EPUB file
            
        Returns:
            Dictionary with metadata
        """
        book = epub.read_epub(epub_path)
        
        metadata = {
            "title": None,
            "authors": [],
            "identifier": None,
            "language": None,
        }
        
        # Get title
        titles = book.get_metadata('DC', 'title')
        if titles:
            metadata["title"] = titles[0][0]
        
        # Get authors
        creators = book.get_metadata('DC', 'creator')
        if creators:
            metadata["authors"] = [author[0] for author in creators]
        
        # Get identifier
        identifiers = book.get_metadata('DC', 'identifier')
        if identifiers:
            metadata["identifier"] = identifiers[0][0]
        
        # Get language
        languages = book.get_metadata('DC', 'language')
        if languages:
            metadata["language"] = languages[0][0]
        
        return metadata


class HTMLProcessor:
    """Processor for HTML content."""
    
    @staticmethod
    def extract_text_elements(html: str) -> List[tuple]:
        """
        Extract text elements from HTML.
        
        Args:
            html: HTML content
            
        Returns:
            List of (element, text) tuples
        """
        soup = BeautifulSoup(html, 'html.parser')
        elements = soup.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li'])
        
        result = []
        for elem in elements:
            text = elem.get_text().strip()
            if text:
                result.append((elem, text))
        
        return result
    
    @staticmethod
    def replace_element_text(soup_element, new_text: str) -> None:
        """
        Replace text content of an element.
        
        Args:
            soup_element: BeautifulSoup element
            new_text: New text content
        """
        soup_element.string = new_text
