"""
CLI script for translating terms using LLM.

Usage:
    python translate_terms_cli.py <input_csv> [--output <output_csv>] [--model <llm_model>]
"""

import argparse
import sys
import os

from backend.config.settings import LLMConfig, TranslationConfig
from backend.core.translator import TermTranslator
from backend.utils.helpers import CSVHandler, FileUtils


def main():
    """Main CLI function."""
    parser = argparse.ArgumentParser(
        description="Translate terminology using LLM API"
    )
    parser.add_argument(
        "input_csv",
        help="Path to input CSV file with terms"
    )
    parser.add_argument(
        "-o", "--output",
        help="Path to output CSV file (default: <input>_translated.csv)"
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
        "-b", "--batch-size",
        type=int,
        help="Batch size for translation (default: from config.py)"
    )
    
    args = parser.parse_args()
    
    # Validate input file
    if not FileUtils.file_exists(args.input_csv):
        print(f"Error: File not found: {args.input_csv}")
        sys.exit(1)
    
    # Determine output file
    if args.output:
        output_csv = args.output
    else:
        base_name = FileUtils.get_base_name(args.input_csv)
        output_csv = f"{base_name}_translated.csv"
    
    # Create configurations with defaults from config.py
    llm_config = LLMConfig(
        model=args.model if args.model else LLMConfig().model,
        api_key=args.api_key if args.api_key else LLMConfig().api_key,
        base_url=args.base_url if args.base_url else LLMConfig().base_url
    )
    
    translation_config = TranslationConfig(
        target_language=args.language if args.language else TranslationConfig().target_language,
        batch_size=args.batch_size if args.batch_size else TranslationConfig().batch_size
    )
    
    # Display configuration
    print("=" * 70)
    print("Term Translation Tool")
    print("=" * 70)
    print(f"\nInput: {args.input_csv}")
    print(f"Output: {output_csv}")
    print(f"Model: {llm_config.model}")
    print(f"Target language: {translation_config.target_language}")
    print(f"Batch size: {translation_config.batch_size}\n")
    
    # Load terms
    try:
        terms = CSVHandler.load_terms(args.input_csv)
        if not terms:
            print("Error: No terms found in CSV file")
            sys.exit(1)
        
        print(f"Loaded {len(terms)} terms\n")
        
        # Translate
        translator = TermTranslator(llm_config, translation_config)
        translated_terms = translator.translate_terms(terms)
        
        # Save
        CSVHandler.save_translations(translated_terms, output_csv)
        print(f"\n✨ Translations saved to: {output_csv}")
        
        # Display sample translations
        print("\nSample translations:")
        for term in translated_terms[:5]:
            print(f"  {term.text} → {term.translation}")
        if len(translated_terms) > 5:
            print(f"  ... and {len(translated_terms) - 5} more")
        
        print("\n" + "=" * 70)
        print("Next step: Translate the entire book")
        print("=" * 70)
        print("\nTo translate the full EPUB book, run:")
        base_name = FileUtils.get_base_name(args.input_csv).replace("_terms", "")
        print(f"  python translate_book_cli.py {base_name}.epub --glossary {output_csv}")
        
    except RuntimeError as e:
        print(f"\nError: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
