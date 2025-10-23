"""
Book translation module for EPUB translation tool.

This module provides functionality to translate entire EPUB books
using RAG (Retrieval-Augmented Generation) for term consistency.
"""

import re
import time
from typing import List, Optional, Dict, Set

from bs4 import BeautifulSoup
from ebooklib import epub
from langchain_openai import ChatOpenAI
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from backend.config.settings import LLMConfig, EmbeddingConfig, TranslationConfig
from backend.models.data_models import Chapter, GlossaryEntry, TranslationProgress, TranslationResult
from backend.services.embeddings import DashScopeEmbeddings
from backend.utils.helpers import (
    EPUBParser,
    HTMLProcessor,
    CSVHandler,
    ProgressManager,
    FileUtils,
    ContextManager
)


class RAGTranslator:
    """RAG-based translator for terminology consistency with hybrid retrieval."""
    
    def __init__(
        self,
        llm_config: Optional[LLMConfig] = None,
        embed_config: Optional[EmbeddingConfig] = None,
        translation_config: Optional[TranslationConfig] = None
    ):
        """
        Initialize RAG translator.
        
        Args:
            llm_config: LLM configuration
            embed_config: Embedding configuration
            translation_config: Translation configuration
        """
        self.llm_config = llm_config or LLMConfig()
        self.embed_config = embed_config or EmbeddingConfig()
        self.translation_config = translation_config or TranslationConfig()
        
        # Initialize LLM and embeddings
        self.llm = ChatOpenAI(**self.llm_config.to_kwargs())
        
        # Initialize embeddings with DashScope-compatible implementation
        embed_kwargs = self.embed_config.to_kwargs()
        self.embeddings = DashScopeEmbeddings(
            model=embed_kwargs.get('model', 'text-embedding-v4'),
            api_key=embed_kwargs.get('api_key', ''),
            base_url=embed_kwargs.get('base_url', 'https://dashscope.aliyuncs.com/compatible-mode/v1')
        )
        
        self.vectorstore = None
        self.retriever = None
        
        # Keyword-based glossary for hybrid retrieval
        self.glossary_dict: Dict[str, GlossaryEntry] = {}  # term -> entry
        self.glossary_entries: List[GlossaryEntry] = []
    
    def load_glossary(self, glossary_csv: str) -> None:
        """
        Load glossary from CSV and build vector store + keyword index.
        
        Args:
            glossary_csv: Path to glossary CSV file
        """
        if not FileUtils.file_exists(glossary_csv):
            print(f"Warning: Glossary file not found: {glossary_csv}")
            print("Translation will proceed without glossary")
            return
        
        # Load glossary entries
        entries = CSVHandler.load_glossary(glossary_csv)
        if not entries:
            print("Warning: Glossary is empty")
            return
        
        print(f"Loaded {len(entries)} glossary entries")
        self.glossary_entries = entries
        
        # Build keyword-based dictionary for exact matching
        for entry in entries:
            self.glossary_dict[entry.term.lower()] = entry
        
        print(f"Built keyword index with {len(self.glossary_dict)} terms")
        
        # Convert to documents
        documents = [
            Document(
                page_content=entry.to_document_content(),
                metadata={
                    "term": entry.term,
                    "translation": entry.translation,
                    "label": entry.label
                }
            )
            for entry in entries
        ]
        
        # Build vector store
        chroma_dir = self.translation_config.chroma_dir
        FileUtils.ensure_directory(chroma_dir)
        
        self.vectorstore = Chroma.from_documents(
            documents=documents,
            embedding=self.embeddings,
            persist_directory=chroma_dir
        )
        
        # Create retriever
        self.retriever = self.vectorstore.as_retriever(
            search_kwargs={"k": self.translation_config.rag_top_k}
        )
        
        print("Glossary vector store built successfully")
    
    def translate_text(
        self, 
        text: str, 
        glossary_context: str = "",
        previous_chapter_summary: Optional[str] = None,
        cumulative_summary: Optional[str] = None
    ) -> TranslationResult:
        """
        Translate text with RAG context and chapter summaries.
        
        Args:
            text: Text to translate
            glossary_context: RAG context (glossary terms)
            previous_chapter_summary: Summary of the previous chapter
            cumulative_summary: Summary of all content up to current chapter
            
        Returns:
            TranslationResult object
        """
        if not text.strip():
            return TranslationResult(original=text, translated=text)
        
        try:
            # Build prompt
            prompt_template = self._build_prompt_template(
                has_glossary=bool(glossary_context),
                has_chapter_context=bool(previous_chapter_summary or cumulative_summary)
            )
            prompt = ChatPromptTemplate.from_template(prompt_template)
            
            # Build translation chain
            chain = (
                {
                    "target_language": lambda _: self.translation_config.target_language,
                    "text": lambda x: x["text"],
                    "glossary_context": lambda x: x.get("glossary_context", ""),
                    "previous_chapter_summary": lambda x: x.get("previous_chapter_summary", ""),
                    "cumulative_summary": lambda x: x.get("cumulative_summary", "")
                }
                | prompt
                | self.llm
                | StrOutputParser()
            )
            
            # Invoke chain
            result = chain.invoke({
                "text": text,
                "glossary_context": glossary_context,
                "previous_chapter_summary": previous_chapter_summary or "",
                "cumulative_summary": cumulative_summary or ""
            })
            
            return TranslationResult(
                original=text,
                translated=result,
                context=glossary_context,
                success=True
            )
        
        except Exception as e:
            return TranslationResult(
                original=text,
                translated=text,
                success=False,
                error=str(e)
            )
    
    def get_rag_context(self, text: str) -> str:
        """
        Get RAG context for text using hybrid retrieval.
        Combines keyword matching with vector similarity search.
        
        Args:
            text: Input text
            
        Returns:
            Formatted context string
        """
        if not self.retriever and not self.glossary_dict:
            return ""
        
        # Combine results from both retrieval methods
        keyword_matches = self._keyword_match(text)
        vector_matches = self._vector_retrieve(text)
        
        # Debug output
        if self.translation_config.debug_rag:
            if keyword_matches or vector_matches:
                print(f"    [RAG Debug] Keyword matches: {len(keyword_matches)}, Vector matches: {len(vector_matches)}")
                if keyword_matches:
                    print(f"    [RAG Debug] Keyword: {[entry.term for entry, _ in keyword_matches[:3]]}")
                if vector_matches:
                    print(f"    [RAG Debug] Vector: {[entry.term for entry, _ in vector_matches[:3]]}")
        
        # Merge and deduplicate
        all_matches = self._merge_results(keyword_matches, vector_matches)
        
        if not all_matches:
            return ""
        
        # Format context
        context_items = []
        for entry, source in all_matches[:10]:  # Top 10 results
            context_items.append(f"- {entry.term} → {entry.translation}")
        
        return "\n".join(context_items)
    
    def _keyword_match(self, text: str) -> List[tuple[GlossaryEntry, str]]:
        """
        Perform keyword-based matching to find terms in text.
        
        Args:
            text: Input text
            
        Returns:
            List of tuples (GlossaryEntry, source='keyword')
        """
        if not self.glossary_dict:
            return []
        
        matches = []
        text_lower = text.lower()
        
        # Sort terms by length (longest first) to match longer phrases first
        sorted_terms = sorted(self.glossary_dict.keys(), key=len, reverse=True)
        
        matched_terms = set()
        for term in sorted_terms:
            # Use word boundary regex for more accurate matching
            pattern = r'\b' + re.escape(term) + r'\b'
            if re.search(pattern, text_lower, re.IGNORECASE):
                if term not in matched_terms:
                    matches.append((self.glossary_dict[term], 'keyword'))
                    matched_terms.add(term)
        
        return matches
    
    def _vector_retrieve(self, text: str) -> List[tuple[GlossaryEntry, str]]:
        """
        Perform vector similarity search.
        
        Args:
            text: Input text
            
        Returns:
            List of tuples (GlossaryEntry, source='vector')
        """
        if not self.retriever:
            return []
        
        try:
            relevant_docs = self.retriever.invoke(text)
            if not relevant_docs:
                return []
            
            matches = []
            for doc in relevant_docs[:5]:  # Top 5 results
                term = doc.metadata.get('term', '')
                translation = doc.metadata.get('translation', '')
                label = doc.metadata.get('label', '')
                
                if term and translation:
                    entry = GlossaryEntry(
                        term=term,
                        translation=translation,
                        label=label
                    )
                    matches.append((entry, 'vector'))
            
            return matches
        
        except Exception as e:
            print(f"Vector retrieval error: {e}")
            return []
    
    def _merge_results(
        self, 
        keyword_matches: List[tuple[GlossaryEntry, str]], 
        vector_matches: List[tuple[GlossaryEntry, str]]
    ) -> List[tuple[GlossaryEntry, str]]:
        """
        Merge and deduplicate results from keyword and vector retrieval.
        Keyword matches are prioritized over vector matches.
        
        Args:
            keyword_matches: Results from keyword matching
            vector_matches: Results from vector retrieval
            
        Returns:
            Merged list of unique results
        """
        # Use dict to track seen terms (deduplicate)
        seen_terms = {}
        merged = []
        
        # Add keyword matches first (higher priority)
        for entry, source in keyword_matches:
            term_key = entry.term.lower()
            if term_key not in seen_terms:
                seen_terms[term_key] = True
                merged.append((entry, 'keyword'))
        
        # Add vector matches that aren't already included
        for entry, source in vector_matches:
            term_key = entry.term.lower()
            if term_key not in seen_terms:
                seen_terms[term_key] = True
                merged.append((entry, 'vector'))
        
        return merged
    
    def generate_chapter_summary(
        self, 
        chapter_content: str,
        chapter_title: str,
        previous_summaries: Optional[str] = None
    ) -> str:
        """
        Generate a summary of a chapter.
        
        Args:
            chapter_content: The translated content of the chapter
            chapter_title: Title of the chapter
            previous_summaries: Cumulative summary of previous chapters
            
        Returns:
            Summary text
        """
        try:
            # Build prompt for summarization
            if previous_summaries:
                summary_prompt = f"""你是一位专业的内容总结专家。请为以下章节生成一个简洁的内容摘要（约200-300字）。

之前章节的内容概要：
{previous_summaries}

当前章节：{chapter_title}

章节内容：
{chapter_content[:3000]}...

请生成本章节的内容摘要，重点关注：
1. 主要情节发展
2. 关键人物和事件
3. 重要的转折点
4. 与前文的关联

摘要："""
            else:
                summary_prompt = f"""你是一位专业的内容总结专家。请为以下章节生成一个简洁的内容摘要（约200-300字）。

章节：{chapter_title}

章节内容：
{chapter_content[:3000]}...

请生成本章节的内容摘要，重点关注：
1. 主要情节发展
2. 关键人物和事件
3. 重要的转折点

摘要："""
            
            # Use LLM to generate summary
            response = self.llm.invoke(summary_prompt)
            if isinstance(response, str):
                summary = response
            else:
                summary = str(response.content) if hasattr(response, 'content') else str(response)
            return summary.strip()
            
        except Exception as e:
            print(f"Error generating chapter summary: {e}")
            return f"本章节：{chapter_title}"
    
    def generate_cumulative_summary(
        self,
        previous_cumulative: Optional[str],
        current_chapter_summary: str
    ) -> str:
        """
        Generate cumulative summary by combining previous cumulative with current chapter.
        
        Args:
            previous_cumulative: Previous cumulative summary
            current_chapter_summary: Summary of current chapter
            
        Returns:
            Updated cumulative summary
        """
        try:
            if not previous_cumulative:
                return current_chapter_summary
            
            prompt = f"""你是一位专业的内容总结专家。请将以下两部分内容整合成一个连贯的总体概要（约300-400字）。

            【之前的故事概要】
            {previous_cumulative}

            【最新章节概要】
            {current_chapter_summary}

            请生成整合后的总体概要，要求：
            1. 保持时间线的连贯性
            2. 突出主要情节发展
            3. 保留关键人物和事件
            4. 简洁明了

            整合后的概要："""
            
            cumulative = self.llm.invoke(prompt)
            if isinstance(cumulative, str):
                cumulative_text = cumulative
            else:
                cumulative_text = str(cumulative.content) if hasattr(cumulative, 'content') else str(cumulative)
            return cumulative_text.strip()
            
        except Exception as e:
            print(f"Error generating cumulative summary: {e}")
            # Fallback: concatenate
            return f"{previous_cumulative}\n\n{current_chapter_summary}"
    
    def _build_prompt_template(self, has_glossary: bool, has_chapter_context: bool) -> str:
        """
        Build prompt template for translation.
        
        Args:
            has_glossary: Whether glossary context is available
            has_chapter_context: Whether chapter context (summaries) is available
            
        Returns:
            Prompt template string
        """
        base_requirements = """翻译要求：
        1. 准确传达原文意思å
        2. 使用自然流畅的{target_language}表达
        3. 保持原文的语气和风格
        4. 只返回翻译后的文本，不要添加任何解释"""
        
        if has_glossary and has_chapter_context:
            return """你是一位专业的图书翻译专家。请将以下英文文本翻译成{target_language}。

        上下文信息：

        【故事发展至此的内容概要】
        {cumulative_summary}

        【上一章内容简介】
        {previous_chapter_summary}

        参考术语表（请严格遵循这些术语的翻译）：
        {glossary_context}

        要翻译的文本：
        {text}

        """ + base_requirements + """
        5. 严格遵循术语表中的专有名词翻译
        6. 结合上下文信息，确保翻译的连贯性和一致性

        翻译："""
        
        elif has_glossary:
            return """你是一位专业的图书翻译专家。请将以下英文文本翻译成{target_language}。

        参考术语表（请严格遵循这些术语的翻译）：
        {glossary_context}

        要翻译的文本：
        {text}

        """ + base_requirements + """
        5. 严格遵循术语表中的专有名词翻译

        翻译："""
        
        elif has_chapter_context:
            return """你是一位专业的图书翻译专家。请将以下英文文本翻译成{target_language}。

        上下文信息：

        【故事发展至此的内容概要】
        {cumulative_summary}

        【上一章内容简介】
        {previous_chapter_summary}

        要翻译的文本：
        {text}

        """ + base_requirements + """
        5. 结合上下文信息，确保翻译的连贯性和一致性

        翻译："""

        else:
            return """你是一位专业的图书翻译专家。请将以下英文文本翻译成{target_language}。

        要翻译的文本：
        {text}

        """ + base_requirements + """

        翻译："""


class EPUBTranslator:
    """Main EPUB book translator."""
    
    def __init__(
        self,
        llm_config: Optional[LLMConfig] = None,
        embed_config: Optional[EmbeddingConfig] = None,
        translation_config: Optional[TranslationConfig] = None
    ):
        """
        Initialize EPUB translator.
        
        Args:
            llm_config: LLM configuration
            embed_config: Embedding configuration
            translation_config: Translation configuration
        """
        self.translation_config = translation_config or TranslationConfig()
        self.translator = RAGTranslator(llm_config, embed_config, translation_config)
        self.progress_manager = ProgressManager(self.translation_config.progress_file)
        
        # Initialize context manager for chapter summaries
        context_file = self.translation_config.context_file
        if not context_file:
            # Fallback: derive from progress_file if not explicitly set
            context_file = self.translation_config.progress_file.replace('_progress.json', '_context.json')
            if context_file == self.translation_config.progress_file:
                # If pattern doesn't match, use a default naming
                import os
                base_name = os.path.splitext(self.translation_config.progress_file)[0]
                context_file = f"{base_name}_context.json"
        
        self.context_manager = ContextManager(context_file)
    
    def translate_epub(
        self,
        input_epub: str,
        output_epub: str,
        glossary_csv: Optional[str] = None,
        max_chapters: Optional[int] = None,
        chapter_indices: Optional[List[int]] = None,
        progress_callback=None
    ) -> str:
        """
        Translate entire EPUB book.
        
        Args:
            input_epub: Input EPUB file path
            output_epub: Output EPUB file path
            glossary_csv: Optional glossary CSV file path
            max_chapters: Maximum number of chapters to translate (None for all)
            chapter_indices: List of specific chapter indices to translate
            progress_callback: Optional callback function(current, total, message)
            
        Returns:
            Path to the translated EPUB file
        """
        print("=" * 70)
        print("EPUB Translation Tool")
        print("=" * 70)
        
        # Create book-specific data directories
        import os
        
        # Get cache directory - use from config or derive from progress file
        cache_dir = self.translation_config.cache_dir
        if not cache_dir:
            # Fallback: derive from progress_file
            cache_dir = self.translation_config.progress_file.replace('_progress.json', '_cache')
            if cache_dir == self.translation_config.progress_file:
                # If pattern doesn't match, use a default naming
                base_name = os.path.splitext(self.translation_config.progress_file)[0]
                cache_dir = f"{base_name}_cache"
        
        FileUtils.ensure_directory(cache_dir)
        print(f"Translation cache directory: {cache_dir}")
        
        # Load glossary
        if glossary_csv:
            self.translator.load_glossary(glossary_csv)
        
        # Load progress
        progress = self.progress_manager.load()
        
        # Read original EPUB
        print(f"\nReading EPUB: {input_epub}")
        book = epub.read_epub(input_epub)
        metadata = EPUBParser.get_metadata(input_epub)
        
        # Create new EPUB
        new_book = self._create_translated_book(book, metadata)
        
        # Extract and translate chapters
        print("\nExtracting chapters...")
        all_chapters = EPUBParser.extract_chapters(input_epub)
        progress.total_chapters = len(all_chapters)
        
        # Determine which chapters to translate
        if chapter_indices is not None:
            print(f"Found {progress.total_chapters} chapters, will translate {len(chapter_indices)} selected chapters: {chapter_indices}")
        elif max_chapters is not None:
            print(f"Found {progress.total_chapters} chapters, will translate first {max_chapters} chapters")
        else:
            print(f"Found {len(all_chapters)} chapters, will translate all")
        
        print(f"Progress: {len(progress.translated_chapters)}/{progress.total_chapters} chapters completed")
        
        # Build a set of indices to translate for quick lookup
        indices_to_translate = set()
        if chapter_indices is not None:
            indices_to_translate = set(chapter_indices)
        elif max_chapters is not None:
            indices_to_translate = set(range(max_chapters))
        else:
            indices_to_translate = set(range(len(all_chapters)))
        
        # Build a mapping from file_name to original book items for copying untranslated chapters
        original_items_map = {}
        for item in book.get_items():
            if item.get_type() == 9:  # Document
                original_items_map[item.get_name()] = item
        
        # Process all chapters in order
        spine_items = []
        total_to_translate = len(indices_to_translate)
        translated_count = 0
        
        import os
        
        for original_idx, chapter in enumerate(all_chapters):
            chapter_id = f"chapter_{original_idx}_{chapter.file_name}"
            
            # Check if this chapter should be translated
            if original_idx in indices_to_translate:
                # Report progress before translating
                if progress_callback:
                    progress_callback(
                        translated_count,
                        total_to_translate,
                        f"Translating chapter {translated_count + 1}/{total_to_translate}: {chapter.title}"
                    )
                
                # Create cache file path for this chapter using original index
                cache_file = os.path.join(cache_dir, f"chapter_{original_idx}.html")
                
                # Skip if already translated
                if chapter_id in progress.translated_chapters:
                    print(f"\nSkipping already translated chapter {original_idx + 1}: {chapter.title}")
                    # Load translated content from cache
                    if FileUtils.file_exists(cache_file):
                        with open(cache_file, 'r', encoding='utf-8') as f:
                            translated_html = f.read()
                        print(f"  Loaded from cache: {cache_file}")
                    else:
                        print(f"  WARNING: Cache file not found, using original content")
                        translated_html = chapter.content
                else:
                    print(f"\nTranslating chapter {original_idx + 1}/{len(all_chapters)}: {chapter.title}")
                    translated_html = self._translate_chapter(chapter, original_idx)
                    
                    # Save translated HTML to cache
                    with open(cache_file, 'w', encoding='utf-8') as f:
                        f.write(translated_html)
                    print(f"  Saved to cache: {cache_file}")
                    
                    # Update progress
                    progress.translated_chapters.append(chapter_id)
                    progress.last_chapter = chapter.title
                    self.progress_manager.save(progress)
                
                # Create new chapter
                new_chapter = epub.EpubHtml(
                    title=chapter.title,
                    file_name=chapter.file_name,
                    lang=self.translation_config.target_language.lower()[:2]
                )
                new_chapter.content = translated_html.encode('utf-8')
                
                new_book.add_item(new_chapter)
                spine_items.append(new_chapter)
                translated_count += 1
            else:
                # Copy untranslated chapter from original book
                if chapter.file_name in original_items_map:
                    original_item = original_items_map[chapter.file_name]
                    new_book.add_item(original_item)
                    spine_items.append(original_item)
                    print(f"\nCopying untranslated chapter {original_idx + 1}: {chapter.title}")
        
        # Copy other resources
        for item in book.get_items():
            if item.get_type() != 9:  # Not a document
                new_book.add_item(item)
        
        # Set navigation
        new_book.add_item(epub.EpubNcx())
        new_book.add_item(epub.EpubNav())
        new_book.spine = ['nav'] + spine_items
        
        # Report progress before saving
        if progress_callback:
            progress_callback(
                total_to_translate,
                total_to_translate,
                "Saving translated book..."
            )
        
        # Save
        print(f"\nSaving translated EPUB: {output_epub}")
        epub.write_epub(output_epub, new_book)
        
        print("\n" + "=" * 70)
        print("✨ Translation completed!")
        print("=" * 70)
        
        return output_epub
    
    def _create_translated_book(self, original_book, metadata: dict) -> epub.EpubBook:
        """
        Create new EPUB book with translated metadata.
        
        Args:
            original_book: Original EPUB book
            metadata: Book metadata
            
        Returns:
            New EpubBook instance
        """
        new_book = epub.EpubBook()
        
        # Set identifier
        identifier = metadata.get("identifier") or "translated_book"
        new_book.set_identifier(identifier)
        
        # Set title
        title = metadata.get("title") or "Unknown"
        target_lang = self.translation_config.target_language
        new_book.set_title(f"{title} ({target_lang}译本)")
        
        # Set language
        new_book.set_language(target_lang.lower()[:2])
        
        # Copy authors
        authors = metadata.get("authors", [])
        for author in authors:
            new_book.add_author(author)
        
        return new_book
    
    def _translate_chapter(self, chapter: Chapter, chapter_index: int) -> str:
        """
        Translate a single chapter with context awareness.
        
        Args:
            chapter: Chapter object
            chapter_index: Index of the chapter (0-based)
            
        Returns:
            Translated HTML content
        """
        # Get chapter context
        previous_summary = self.context_manager.get_previous_chapter_summary(chapter_index)
        cumulative_summary = self.context_manager.get_cumulative_summary(chapter_index)
        
        if previous_summary:
            print(f"  Using previous chapter summary for context")
        if cumulative_summary:
            print(f"  Using cumulative summary for context")
        
        # Extract text elements (this creates a new soup internally)
        text_elements = HTMLProcessor.extract_text_elements(chapter.content)
        
        total = len(text_elements)
        translated_count = 0
        translated_texts = []  # Store translated text for summary generation
        
        for elem, text in text_elements:
            # Get RAG context (glossary)
            glossary_context = self.translator.get_rag_context(text)
            
            # Translate with all context
            result = self.translator.translate_text(
                text,
                glossary_context=glossary_context,
                previous_chapter_summary=previous_summary,
                cumulative_summary=cumulative_summary
            )
            
            if result.success:
                HTMLProcessor.replace_element_text(elem, result.translated)
                translated_texts.append(result.translated)
                translated_count += 1
            else:
                print(f"  Translation error: {result.error}")
            
            # Progress indicator
            if translated_count % 5 == 0:
                print(f"  Progress: {translated_count}/{total}")
            
            # Rate limiting
            time.sleep(0.5)
        
        print(f"  Chapter completed: {translated_count}/{total} elements")
        
        # Get the root soup from the modified elements
        if text_elements:
            # Navigate up to the root from the first element
            root = text_elements[0][0]
            while root.parent is not None:
                root = root.parent
            translated_html = str(root)
        else:
            # Fallback if no elements
            translated_html = chapter.content
        
        # Generate chapter summary if not already exists
        if not self.context_manager.has_summary(chapter_index):
            print(f"  Generating chapter summary...")
            
            # Combine translated texts for summary generation
            chapter_text = "\n".join(translated_texts[:50])  # Use first 50 paragraphs
            
            # Generate this chapter's summary
            chapter_summary = self.translator.generate_chapter_summary(
                chapter_content=chapter_text,
                chapter_title=chapter.title,
                previous_summaries=cumulative_summary
            )
            
            # Generate cumulative summary
            new_cumulative = self.translator.generate_cumulative_summary(
                previous_cumulative=cumulative_summary,
                current_chapter_summary=chapter_summary
            )
            
            # Save summary
            from backend.models.data_models import ChapterSummary
            summary_obj = ChapterSummary(
                chapter_index=chapter_index,
                chapter_title=chapter.title,
                summary=chapter_summary,
                cumulative_summary=new_cumulative
            )
            self.context_manager.add_summary(summary_obj)
            print(f"  Chapter summary generated and saved")
        
        return translated_html
