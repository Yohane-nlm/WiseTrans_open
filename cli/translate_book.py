"""
CLI script for translating EPUB books.

Usage:
    python translate_book_cli.py <input_epub> [--output <output_epub>] [--glossary <csv_file>]
"""

import argparse
import sys

from backend.config.settings import LLMConfig, EmbeddingConfig, TranslationConfig, get_book_data_dir
from backend.core.book_translator import EPUBTranslator
from backend.utils.helpers import FileUtils


def main():
    """Main CLI function."""
    parser = argparse.ArgumentParser(
        description="Translate EPUB books using RAG-enhanced LLM translation"
    )
    parser.add_argument(
        "input_epub",
        help="Path to input EPUB file"
    )
    parser.add_argument(
        "-o", "--output",
        help="Path to output EPUB file (default: <input>_translated.epub)"
    )
    parser.add_argument(
        "-g", "--glossary",
        help="Path to glossary CSV file (optional)"
    )
    parser.add_argument(
        "-m", "--model",
        help="LLM model to use (default: from config.py)"
    )
    parser.add_argument(
        "-k", "--api-key",
        help="API key (default: from config.py)"
    )
    parser.add_argument(
        "-u", "--base-url",
        help="API base URL (default: from config.py)"
    )
    parser.add_argument(
        "-l", "--language",
        help="Target language (default: from config.py)"
    )
    parser.add_argument(
        "-p", "--progress-file",
        help="Progress file path (default: <input>_progress.json)"
    )
    parser.add_argument(
        "--embed-model",
        help="Embedding model (default: from config.py)"
    )
    parser.add_argument(
        "--max-chapters",
        type=int,
        help="Maximum number of chapters to translate (default: all chapters)"
    )
    
    args = parser.parse_args()
    
    # Validate input file
    if not FileUtils.file_exists(args.input_epub):
        print(f"Error: File not found: {args.input_epub}")
        sys.exit(1)
    
    # Determine output file
    if args.output:
        output_epub = args.output
    else:
        base_name = FileUtils.get_base_name(args.input_epub)
        output_epub = f"{base_name}_translated.epub"
    
    # Generate book_id from file content (consistent with Web API)
    # Use MD5 hash of file contents to ensure same file = same ID
    print(f"Calculating book ID from file content...")
    book_id = FileUtils.generate_book_id(args.input_epub)
    
    # Get book-specific data directories
    book_data = get_book_data_dir(book_id)
    
    # Override progress file if provided
    if args.progress_file:
        progress_file = args.progress_file
    else:
        progress_file = book_data["progress_file"]
    
    # Create configurations with defaults from config.py
    llm_config = LLMConfig(
        model=args.model if args.model else LLMConfig().model,
        api_key=args.api_key if args.api_key else LLMConfig().api_key,
        base_url=args.base_url if args.base_url else LLMConfig().base_url
    )
    
    embed_config = EmbeddingConfig(
        model=args.embed_model if args.embed_model else EmbeddingConfig().model,
        api_key=args.api_key if args.api_key else LLMConfig().api_key,
        base_url=args.base_url if args.base_url else LLMConfig().base_url
    )
    
    translation_config = TranslationConfig(
        target_language=args.language if args.language else TranslationConfig().target_language,
        progress_file=progress_file,
        chroma_dir=book_data["chroma_dir"],
        cache_dir=book_data["cache_dir"],
        context_file=book_data["context_file"]
    )
    
    # Display configuration
    print("=" * 70)
    print("EPUB Book Translation Tool")
    print("=" * 70)
    print(f"\nInput: {args.input_epub}")
    print(f"Output: {output_epub}")
    print(f"Glossary: {args.glossary or 'None'}")
    print(f"Model: {llm_config.model}")
    print(f"Target language: {translation_config.target_language}")
    print(f"Max chapters: {args.max_chapters if args.max_chapters else 'All'}")
    print(f"Book ID: {book_id}")
    print(f"Data directory: {book_data['base_dir']}")
    print(f"Progress file: {progress_file}\n")
    
    # Confirm
    response = input("Start translation? This may take a while. (y/n): ").strip().lower()
    if response != 'y':
        print("Translation cancelled.")
        sys.exit(0)
    
    # Translate
    try:
        translator = EPUBTranslator(llm_config, embed_config, translation_config)
        translator.translate_epub(
            input_epub=args.input_epub,
            output_epub=output_epub,
            glossary_csv=args.glossary,
            max_chapters=args.max_chapters
        )
        
        print("\n" + "=" * 70)
        print("Generated files:")
        print("=" * 70)
        print(f"  Translated book: {output_epub}")
        print(f"  Book data directory: {book_data['base_dir']}")
        print(f"  - Progress file: {progress_file}")
        print(f"  - Context file: {book_data['context_file']}")
        print(f"  - Translation cache: {book_data['cache_dir']}")
        print(f"  - Vector database: {book_data['chroma_dir']}")
        if args.glossary:
            print(f"  Glossary: {args.glossary}")
        
    except Exception as e:
        print(f"\nError during translation: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
