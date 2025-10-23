"""
Term translation module for EPUB translation tool.

This module provides functionality to translate terminology using LLM APIs.
"""

import time
from typing import List, Optional

from openai import OpenAI

from backend.config.settings import LLMConfig, TranslationConfig
from backend.models.data_models import Term


class TermTranslator:
    """Translates terminology using LLM API."""
    
    def __init__(
        self,
        llm_config: Optional[LLMConfig] = None,
        translation_config: Optional[TranslationConfig] = None
    ):
        """
        Initialize term translator.
        
        Args:
            llm_config: LLM configuration
            translation_config: Translation configuration
        """
        self.llm_config = llm_config or LLMConfig()
        self.translation_config = translation_config or TranslationConfig()
        self.client = self._init_client()
    
    def _init_client(self) -> OpenAI:
        """Initialize OpenAI client."""
        client_kwargs = {}
        if self.llm_config.api_key:
            client_kwargs['api_key'] = self.llm_config.api_key
        if self.llm_config.base_url:
            client_kwargs['base_url'] = self.llm_config.base_url
        
        try:
            return OpenAI(**client_kwargs)
        except Exception as e:
            raise RuntimeError(
                f"Failed to initialize OpenAI client: {e}. "
                "Please ensure OPENAI_API_KEY environment variable is set "
                "or provide api_key parameter."
            )
    
    def translate_terms(self, terms: List[Term], progress_callback=None) -> List[Term]:
        """
        Translate list of terms.
        
        Args:
            terms: List of Term objects to translate
            progress_callback: Optional callback function(current, total, message)
            
        Returns:
            List of Term objects with translations
        """
        if not terms:
            return []
        
        print(f"Translating {len(terms)} terms...")
        print(f"Using model: {self.llm_config.model}\n")
        
        batch_size = self.translation_config.batch_size
        translated_terms = []
        total_batches = (len(terms) - 1) // batch_size + 1
        
        for i in range(0, len(terms), batch_size):
            batch = terms[i:i + batch_size]
            batch_num = i // batch_size + 1
            print(f"Translating batch {batch_num}/{total_batches}...")
            
            # Report progress
            if progress_callback:
                progress_callback(
                    i,
                    len(terms),
                    f"Translating batch {batch_num}/{total_batches} ({i + batch_size}/{len(terms)} terms)"
                )
            
            try:
                batch_translations = self._translate_batch(batch)
                translated_terms.extend(batch_translations)
            except Exception as e:
                print(f"Error translating batch: {e}")
                # Add original terms as fallback
                translated_terms.extend(batch)
            
            # Rate limiting
            time.sleep(1)
        
        # Report completion
        if progress_callback:
            progress_callback(len(terms), len(terms), "Translation completed")
        
        print(f"\n✨ Translation completed: {len(translated_terms)} terms")
        return translated_terms
    
    def _translate_batch(self, terms: List[Term]) -> List[Term]:
        """
        Translate a batch of terms.
        
        Args:
            terms: Batch of Term objects
            
        Returns:
            List of Term objects with translations
        """
        # Build prompt
        terms_list = "\n".join([
            f"{idx + 1}. {term.text}"
            for idx, term in enumerate(terms)
        ])
        
        prompt = self._build_translation_prompt(terms_list)
        
        # Call LLM
        response = self.client.chat.completions.create(
            model=self.llm_config.model,
            messages=[
                {
                    "role": "system",
                    "content": "你是一个专业的翻译助手，擅长翻译书籍中的专有名词。"
                },
                {"role": "user", "content": prompt}
            ],
            temperature=self.llm_config.temperature
        )
        
        translation_text = response.choices[0].message.content or ""
        
        # Parse translations
        translations = self._parse_translations(translation_text)
        
        # Update terms with translations
        result = []
        for term in terms:
            term.translation = translations.get(term.text, term.text)
            result.append(term)
        
        return result
    
    def _build_translation_prompt(self, terms_list: str) -> str:
        """
        Build translation prompt.
        
        Args:
            terms_list: Formatted list of terms
            
        Returns:
            Translation prompt
        """
        target_lang = self.translation_config.target_language
        
        return f"""请将以下英文术语翻译成{target_lang}。这些是从一本书中提取的专有名词，包括人名、地名、组织名等。
请保持专有名词的准确性和一致性。

术语列表：
{terms_list}

请按照以下格式返回翻译结果，每行一个：
1. [原文] -> [译文]
2. [原文] -> [译文]
...

注意：
- 人名请音译
- 地名使用标准译名
- 公司/组织名称根据常见译法翻译
- 如果某个术语不需要翻译（如已是通用名词），可以保持原文"""
    
    def _parse_translations(self, translation_text: str) -> dict:
        """
        Parse translations from LLM response.
        
        Args:
            translation_text: LLM response text
            
        Returns:
            Dictionary mapping original terms to translations
        """
        translations = {}
        
        for line in translation_text.strip().split('\n'):
            line = line.strip()
            if '->' in line:
                # Remove line number and dot
                line = line.split('.', 1)[-1].strip()
                parts = line.split('->')
                
                if len(parts) == 2:
                    original = parts[0].strip().strip('[]')
                    translated = parts[1].strip().strip('[]')
                    translations[original] = translated                
        
        return translations
