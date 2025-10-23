"""
Custom embeddings wrapper for DashScope API compatibility.
"""

from typing import List
from openai import OpenAI
from langchain_core.embeddings import Embeddings


class DashScopeEmbeddings(Embeddings):
    """Custom embeddings class for Aliyun DashScope API."""
    
    def __init__(self, model: str, api_key: str, base_url: str):
        """
        Initialize DashScope embeddings.
        
        Args:
            model: Model name (e.g., 'text-embedding-v4')
            api_key: DashScope API key
            base_url: API base URL
        """
        self.model = model
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url
        )
    
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        Embed a list of documents.
        
        Args:
            texts: List of text strings to embed
            
        Returns:
            List of embeddings (each embedding is a list of floats)
        """
        if not texts:
            return []
        
        # DashScope has a batch size limit of 10
        batch_size = 10
        all_embeddings = []
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            
            # DashScope supports batch embedding
            response = self.client.embeddings.create(
                model=self.model,
                input=batch
            )
            
            # Extract embeddings from response
            batch_embeddings = [data.embedding for data in response.data]
            all_embeddings.extend(batch_embeddings)
        
        return all_embeddings
    
    def embed_query(self, text: str) -> List[float]:
        """
        Embed a single query text.
        
        Args:
            text: Text string to embed
            
        Returns:
            Embedding as a list of floats
        """
        response = self.client.embeddings.create(
            model=self.model,
            input=text
        )
        
        return response.data[0].embedding
