"""
Term extraction module for EPUB translation tool.

This module provides functionality to extract named entities from EPUB files
using spaCy NER and normalize them for translation.
"""

import re
from collections import defaultdict
from typing import Dict, Mapping, Set, Optional

import spacy
from spacy.language import Language

from backend.config.settings import TermExtractionConfig, DEFAULT_ENTITY_LABELS
from backend.models.data_models import Term, TermExtractionStats, EntityLabel
from backend.utils.helpers import EPUBParser, TextNormalizer, FileUtils


class TermExtractor:
    """Extracts and normalizes terminology from EPUB files."""
    
    def __init__(self, config: Optional[TermExtractionConfig] = None):
        """
        Initialize term extractor.
        
        Args:
            config: Configuration for term extraction
        """
        self.config = config or TermExtractionConfig()
        self.nlp: Optional[Language] = None
        self._load_spacy_model()
    
    def _load_spacy_model(self) -> None:
        """Load spaCy model."""
        try:
            self.nlp = spacy.load(self.config.spacy_model)
        except OSError:
            raise RuntimeError(
                f"spaCy model '{self.config.spacy_model}' not found. "
                f"Please install it using: python -m spacy download {self.config.spacy_model}"
            )
    
    def extract_from_epub(self, epub_path: str) -> Dict[str, Set[str]]:
        """
        Extract terms from EPUB file.
        
        Args:
            epub_path: Path to EPUB file
            
        Returns:
            Dictionary mapping entity labels to sets of terms
        """
        if not FileUtils.file_exists(epub_path):
            raise FileNotFoundError(f"EPUB file not found: {epub_path}")
        
        if not self.nlp:
            raise RuntimeError("spaCy model not loaded")
        
        print(f"Extracting terms from '{epub_path}'...")
        
        # Extract full text
        full_text = EPUBParser.extract_text(epub_path)
        
        # Process with spaCy
        self.nlp.max_length = len(full_text) + 100
        doc = self.nlp(full_text)
        
        # Extract and normalize entities
        stats = TermExtractionStats()
        terms = self._extract_and_normalize_entities(doc, stats)
        
        print("Term extraction completed.")
        print(stats)
        
        return terms
    
    def _extract_and_normalize_entities(
        self,
        doc,
        stats: TermExtractionStats
    ) -> Dict[str, Set[str]]:
        """
        Extract entities from spaCy doc and normalize them.
        
        Args:
            doc: spaCy Doc object
            stats: Statistics tracker
            
        Returns:
            Dictionary mapping labels to sets of normalized terms
        """
        # Collect raw and normalized entities
        raw_terms = defaultdict(set)
        norm_to_raw = defaultdict(lambda: defaultdict(set))
        
        for ent in doc.ents:
            stats.total_entities += 1
            
            if ent.label_ not in self.config.entity_labels:
                continue
            
            term_text = ent.text.strip()
            if not TextNormalizer.is_valid_term(term_text):
                continue
            
            normalized = TextNormalizer.normalize(term_text)
            raw_terms[ent.label_].add(term_text)
            norm_to_raw[ent.label_][normalized].add(term_text)
        
        # Filter to keep only longest entities (remove substrings)
        final_terms = self._filter_substring_terms(norm_to_raw, stats)
        
        return final_terms
    
    def _filter_substring_terms(
        self,
        norm_to_raw: Mapping[str, Mapping[str, Set[str]]],
        stats: TermExtractionStats
    ) -> Dict[str, Set[str]]:
        """
        Filter terms to keep only longest variants (remove substrings).
        
        Args:
            norm_to_raw: Mapping from label -> normalized -> raw terms
            stats: Statistics tracker
            
        Returns:
            Dictionary mapping labels to sets of filtered terms
        """
        final_terms = defaultdict(set)
        
        for label, norm_dict in norm_to_raw.items():
            # Sort by length (longest first)
            norm_list = sorted(norm_dict.keys(), key=len, reverse=True)
            filtered = []
            
            for i, norm in enumerate(norm_list):
                # Check if this is a substring of any longer term
                is_substring = any(
                    norm in other and norm != other
                    for other in norm_list[:i]
                )
                if not is_substring:
                    filtered.append(norm)
            
            # Select best raw variant for each normalized term
            for norm in filtered:
                raw_variants = norm_dict[norm]
                # Choose longest raw variant
                best = max(raw_variants, key=len)
                final_terms[label].add(best)
                stats.add_term(label)
        
        return dict(final_terms)


class TermNormalizer:
    """Normalize terms for better matching and deduplication."""
    
    @staticmethod
    def normalize(text: str) -> str:
        """
        Normalize term text.
        
        Operations:
        - Convert to lowercase
        - Remove possessive 's
        - Remove punctuation
        - Normalize whitespace
        
        Args:
            text: Input text
            
        Returns:
            Normalized text
        """
        text = text.lower()
        text = re.sub(r"'s\b", "", text)
        text = re.sub(r"[\.,;:!?()\[\]{}'\"]", "", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()
    
    @staticmethod
    def is_substring_of_any(term: str, others: list) -> bool:
        """
        Check if term is substring of any other term.
        
        Args:
            term: Term to check
            others: List of other terms
            
        Returns:
            True if term is substring of any other term
        """
        return any(term in other and term != other for other in others)
