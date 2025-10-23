"""
API models for FastAPI endpoints.

Pydantic models for request/response validation and serialization.
"""

from typing import Optional, List, Dict
from pydantic import BaseModel, Field


class TermResponse(BaseModel):
    """Term extraction response."""
    label: str
    term: str
    translation: Optional[str] = None


class TermItem(BaseModel):
    """Individual term item."""
    text: str
    label: str
    normalized: Optional[str] = None


class TermExtractionRequest(BaseModel):
    """Request to extract terms from uploaded EPUB."""
    book_id: str = Field(..., description="Unique identifier for the uploaded book")


class TermExtractionResponse(BaseModel):
    """Response from term extraction."""
    book_id: str
    terms_file: str
    total_terms: int
    terms_by_label: Dict[str, int]
    terms: Optional[List[TermItem]] = Field(default_factory=list, description="List of extracted terms")


class TermTranslationRequest(BaseModel):
    """Request to translate extracted terms."""
    book_id: str = Field(..., description="Book identifier")
    terms_file: str = Field(..., description="Path to terms CSV file")
    model: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None
    target_language: Optional[str] = "中文"
    batch_size: Optional[int] = 20


class TermTranslationResponse(BaseModel):
    """Response from term translation."""
    book_id: str
    translated_file: str
    total_translated: int


class BookTranslationRequest(BaseModel):
    """Request to translate entire book."""
    book_id: str = Field(..., description="Book identifier")
    glossary_file: Optional[str] = None
    model: Optional[str] = None
    embedding_model: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None
    target_language: Optional[str] = "中文"
    use_rag: Optional[bool] = True
    chapter_indices: Optional[List[int]] = Field(None, description="Specific chapter indices to translate (0-based). If None, translate all chapters.")


class BookTranslationResponse(BaseModel):
    """Response from book translation."""
    book_id: str
    status: str
    output_file: Optional[str] = None
    message: str


class TranslationProgressResponse(BaseModel):
    """Translation progress information."""
    book_id: str
    total_chapters: int
    translated_chapters: int
    current_chapter: Optional[str] = None
    completion_percentage: float
    status: str
    failed_chapters: List[str] = []


class UploadResponse(BaseModel):
    """Response from file upload."""
    book_id: str
    filename: str
    file_path: str
    message: str


class TaskStatusResponse(BaseModel):
    """Background task status."""
    task_id: str
    status: str  # pending, running, completed, failed
    progress: Optional[float] = None
    message: Optional[str] = None
    result: Optional[dict] = None
    error: Optional[str] = None


class ChapterInfo(BaseModel):
    """Chapter information with preview."""
    index: int = Field(..., description="Chapter index (0-based)")
    title: str = Field(..., description="Chapter title")
    preview: str = Field(..., description="First sentence preview")
    file_name: str = Field(..., description="Chapter file name")


class ChaptersResponse(BaseModel):
    """Response containing all chapters information."""
    book_id: str
    total_chapters: int
    chapters: List[ChapterInfo]


class ErrorResponse(BaseModel):
    """Error response."""
    error: str
    detail: Optional[str] = None
