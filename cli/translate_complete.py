"""
Complete EPUB translation pipeline CLI.

This script provides an interactive workflow for the complete translation process:
1. Extract terms from EPUB
2. Translate terms using LLM
3. Translate entire book with RAG

Usage:
    python translate_complete_cli.py <epub_file>
"""

import argparse
import sys
import os
from typing import Optional

from backend.config.settings import LLMConfig, EmbeddingConfig, TranslationConfig, TermExtractionConfig
from backend.core.extractor import TermExtractor
from backend.core.translator import TermTranslator
from backend.core.book_translator import EPUBTranslator
from backend.utils.helpers import CSVHandler, FileUtils


def print_section(title: str):
    """Print section header."""
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def confirm(message: str) -> bool:
    """Get user confirmation."""
    response = input(f"\n{message} (y/n): ").strip().lower()
    return response == 'y'


def main():
    """Main CLI function."""
    parser = argparse.ArgumentParser(
        description="Complete EPUB translation pipeline"
    )
    parser.add_argument(
        "epub_file",
        help="Path to input EPUB file"
    )
    parser.add_argument(
        "--model",
        help="LLM model (default: from config.py)"
    )
    parser.add_argument(
        "--api-key",
        help="API key (default: from config.py)"
    )
    parser.add_argument(
        "--base-url",
        help="API base URL (default: from config.py)"
    )
    parser.add_argument(
        "--language",
        help="Target language (default: from config.py)"
    )
    parser.add_argument(
        "--skip-extract",
        action="store_true",
        help="Skip term extraction if CSV exists"
    )
    parser.add_argument(
        "--skip-translate-terms",
        action="store_true",
        help="Skip term translation if CSV exists"
    )
    parser.add_argument(
        "--max-chapters",
        type=int,
        help="Maximum number of chapters to translate (default: all chapters)"
    )
    
    args = parser.parse_args()
    
    # Validate input
    if not FileUtils.file_exists(args.epub_file):
        print(f"Error: File not found: {args.epub_file}")
        sys.exit(1)
    
    # Prepare file paths
    base_name = FileUtils.get_base_name(args.epub_file)
    terms_csv = f"{base_name}_terms.csv"
    translated_csv = f"{base_name}_terms_translated.csv"
    output_epub = f"{base_name}_translated.epub"
    progress_file = f"{base_name}_progress.json"
    
    # Print overview
    print_section("EPUB Complete Translation Pipeline")
    print(f"\nInput file: {args.epub_file}")
    print(f"Model: {args.model if args.model else LLMConfig().model}")
    print(f"Target language: {args.language if args.language else TranslationConfig().target_language}")
    print(f"\nGenerated files:")
    print(f"  1. Terms: {terms_csv}")
    print(f"  2. Translations: {translated_csv}")
    print(f"  3. Book: {output_epub}")
    print(f"  4. Progress: {progress_file}")
    
    # ========== Step 1: Extract Terms ==========
    print_section("Step 1: Extract Terms")
    
    if FileUtils.file_exists(terms_csv) and args.skip_extract:
        print(f"\nTerms file already exists: {terms_csv}")
        print("Skipping extraction...")
    else:
        if FileUtils.file_exists(terms_csv):
            if not confirm(f"Terms file exists. Re-extract?"):
                print("Using existing terms file.")
            else:
                extract_terms(args.epub_file, terms_csv)
        else:
            extract_terms(args.epub_file, terms_csv)
    
    # ========== Step 2: Translate Terms ==========
    print_section("Step 2: Translate Terms")
    
    if FileUtils.file_exists(translated_csv) and args.skip_translate_terms:
        print(f"\nTranslated terms file already exists: {translated_csv}")
        print("Skipping term translation...")
    else:
        if FileUtils.file_exists(translated_csv):
            if not confirm(f"Translated terms file exists. Re-translate?"):
                print("Using existing translations.")
            else:
                translate_terms(
                    terms_csv, translated_csv,
                    args.model, args.api_key, args.base_url, args.language
                )
        else:
            translate_terms(
                terms_csv, translated_csv,
                args.model, args.api_key, args.base_url, args.language
            )
    
    # ========== Step 3: Translate Book ==========
    print_section("Step 3: Translate Book")
    
    if not confirm("Start translating the entire book? This may take a while."):
        print("\nTranslation cancelled.")
        print(f"\nYou can resume later by running:")
        print(f"  python translate_book_cli.py {args.epub_file} --glossary {translated_csv}")
        sys.exit(0)
    
    translate_book(
        args.epub_file, output_epub, translated_csv,
        args.model, args.api_key, args.base_url, args.language, progress_file,
        args.max_chapters
    )
    
    # ========== Complete ==========
    print_section("Translation Complete!")
    print(f"\nAll generated files:")
    print(f"  ✓ Terms: {terms_csv}")
    print(f"  ✓ Translations: {translated_csv}")
    print(f"  ✓ Translated book: {output_epub}")
    print(f"  ✓ Progress: {progress_file}")
    print(f"\nYou can now open the translated EPUB in your e-reader!")


def extract_terms(epub_file: str, output_csv: str):
    """Extract terms from EPUB."""
    print(f"\nExtracting terms from: {epub_file}")
    
    config = TermExtractionConfig()
    extractor = TermExtractor(config)
    
    try:
        terms = extractor.extract_from_epub(epub_file)
        CSVHandler.save_terms(terms, output_csv)
        print(f"✓ Terms saved to: {output_csv}")
    except Exception as e:
        print(f"✗ Error extracting terms: {e}")
        sys.exit(1)


def translate_terms(
    input_csv: str, output_csv: str,
    model: str, api_key: str, base_url: str, language: str
):
    """Translate terms using LLM."""
    print(f"\nTranslating terms from: {input_csv}")
    
    llm_config = LLMConfig(
        model=model if model else LLMConfig().model,
        api_key=api_key if api_key else LLMConfig().api_key,
        base_url=base_url if base_url else LLMConfig().base_url
    )
    
    translation_config = TranslationConfig(
        target_language=language if language else TranslationConfig().target_language,
        batch_size=20
    )
    
    try:
        terms = CSVHandler.load_terms(input_csv)
        translator = TermTranslator(llm_config, translation_config)
        translated_terms = translator.translate_terms(terms)
        CSVHandler.save_translations(translated_terms, output_csv)
        print(f"✓ Translations saved to: {output_csv}")
    except Exception as e:
        print(f"✗ Error translating terms: {e}")
        sys.exit(1)


def translate_book(
    input_epub: str, output_epub: str, glossary_csv: str,
    model: str, api_key: str, base_url: str, language: str, progress_file: str,
    max_chapters: Optional[int] = None
):
    """Translate entire book."""
    print(f"\nTranslating book: {input_epub}")
    
    llm_config = LLMConfig(
        model=model if model else LLMConfig().model,
        api_key=api_key if api_key else LLMConfig().api_key,
        base_url=base_url if base_url else LLMConfig().base_url
    )
    
    embed_config = EmbeddingConfig(
        api_key=api_key if api_key else LLMConfig().api_key,
        base_url=base_url if base_url else LLMConfig().base_url
    )
    
    translation_config = TranslationConfig(
        target_language=language if language else TranslationConfig().target_language,
        progress_file=progress_file
    )
    
    try:
        translator = EPUBTranslator(llm_config, embed_config, translation_config)
        translator.translate_epub(input_epub, output_epub, glossary_csv, max_chapters)
        print(f"✓ Translated book saved to: {output_epub}")
    except Exception as e:
        print(f"✗ Error translating book: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
