"""
WiseTrans - FastAPI main application.

A web-based interface for translating EPUB books with AI assistance.
"""

import os
import sys
import uuid
import asyncio
from pathlib import Path
from typing import Dict, Optional
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.api.schemas import (
    UploadResponse,
    TermExtractionRequest,
    TermExtractionResponse,
    TermTranslationRequest,
    TermTranslationResponse,
    BookTranslationRequest,
    BookTranslationResponse,
    TranslationProgressResponse,
    TaskStatusResponse,
    ErrorResponse,
    ChapterInfo,
    ChaptersResponse
)
from backend.config.settings import (
    LLMConfig,
    EmbeddingConfig,
    TranslationConfig,
    TermExtractionConfig,
    get_book_data_dir
)
from backend.core.extractor import TermExtractor
from backend.core.translator import TermTranslator
from backend.core.book_translator import EPUBTranslator
from backend.utils.helpers import CSVHandler, FileUtils, ProgressManager


# Initialize FastAPI app
app = FastAPI(
    title="WiseTrans API",
    description="AI-powered EPUB translation with terminology management",
    version="1.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# File storage configuration
UPLOAD_DIR = Path("./uploads")
OUTPUT_DIR = Path("./outputs")
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# Background task tracking
tasks: Dict[str, Dict] = {}


# ============================================================================
# Utility Functions
# ============================================================================

def get_book_paths(book_id: str) -> Dict[str, str]:
    """Get file paths for a book."""
    return {
        "epub": str(UPLOAD_DIR / f"{book_id}.epub"),
        "terms": str(OUTPUT_DIR / f"{book_id}_terms.csv"),
        "terms_translated": str(OUTPUT_DIR / f"{book_id}_terms_translated.csv"),
        "translated_epub": str(OUTPUT_DIR / f"{book_id}_translated.epub"),
        "progress": str(OUTPUT_DIR / f"{book_id}_progress.json"),
        "context": str(OUTPUT_DIR / f"{book_id}_context.json"),
    }


def update_task_status(task_id: str, status: str, progress: Optional[float] = None, 
                       message: Optional[str] = None, result: Optional[dict] = None,
                       error: Optional[str] = None):
    """Update background task status."""
    tasks[task_id] = {
        "status": status,
        "progress": progress,
        "message": message,
        "result": result,
        "error": error,
        "updated_at": datetime.now().isoformat()
    }
    # Log progress updates for debugging
    print(f"[Task {task_id[:8]}] Status: {status}, Progress: {progress}, Message: {message}")


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/api")
async def api_root():
    """API root endpoint - provides API information."""
    return {
        "message": "EPUB Translation Tool API",
        "version": "1.0.0",
        "endpoints": {
            "upload": "/api/upload",
            "extract_terms": "/api/extract-terms",
            "translate_terms": "/api/translate-terms",
            "translate_book": "/api/translate-book",
            "progress": "/api/progress/{book_id}",
            "download": "/api/download/{book_id}/{file_type}"
        }
    }


@app.post("/api/upload", response_model=UploadResponse)
async def upload_epub(file: UploadFile = File(...)):
    """
    Upload an EPUB file.
    
    Args:
        file: EPUB file to upload
        
    Returns:
        UploadResponse with book_id and file information
    """
    if not file.filename or not file.filename.endswith('.epub'):
        raise HTTPException(status_code=400, detail="Only EPUB files are allowed")
    
    try:
        # Read file contents
        contents = await file.read()
        
        # Generate book ID from MD5 hash of file contents
        book_id = FileUtils.generate_book_id(contents)
        
        # Save uploaded file
        file_path = UPLOAD_DIR / f"{book_id}.epub"
        
        # # Check if file already exists (idempotent upload)
        # if file_path.exists():
        #     return UploadResponse(
        #         book_id=book_id,
        #         filename=file.filename,
        #         file_path=str(file_path),
        #         message="File already exists (same content)"
        #     )
        
        # Save new file
        with open(file_path, "wb") as f:
            f.write(contents)
        
        return UploadResponse(
            book_id=book_id,
            filename=file.filename,
            file_path=str(file_path),
            message="File uploaded successfully"
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload file: {str(e)}")


@app.get("/api/chapters/{book_id}", response_model=ChaptersResponse)
async def get_chapters(book_id: str):
    """
    Get chapters information from uploaded EPUB.
    
    Args:
        book_id: Book identifier
        
    Returns:
        ChaptersResponse with list of chapters with titles and previews
    """
    from backend.utils.helpers import EPUBParser
    from bs4 import BeautifulSoup
    import re
    
    paths = get_book_paths(book_id)
    
    if not os.path.exists(paths["epub"]):
        raise HTTPException(status_code=404, detail="Book not found")
    
    try:
        # Extract chapters
        chapters = EPUBParser.extract_chapters(paths["epub"])
        
        # Prepare chapter info with preview
        chapters_info = []
        for idx, chapter in enumerate(chapters):
            # Extract first sentence from content
            soup = BeautifulSoup(chapter.content, 'html.parser')
            text = soup.get_text(separator=' ', strip=True)
            
            # Get first sentence (up to first period, question mark, or exclamation)
            sentences = re.split(r'[.!?]+\s+', text)
            preview = sentences[0] if sentences else text[:100]
            
            # Limit preview length
            if len(preview) > 150:
                preview = preview[:147] + "..."
            
            chapters_info.append(ChapterInfo(
                index=idx,
                title=chapter.title,
                preview=preview,
                file_name=chapter.file_name
            ))
        
        return ChaptersResponse(
            book_id=book_id,
            total_chapters=len(chapters_info),
            chapters=chapters_info
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to extract chapters: {str(e)}")


@app.post("/api/extract-terms", response_model=TermExtractionResponse)
async def extract_terms(request: TermExtractionRequest):
    """
    Extract terms from uploaded EPUB.
    
    Args:
        request: TermExtractionRequest with book_id
        
    Returns:
        TermExtractionResponse with extracted terms information
    """
    paths = get_book_paths(request.book_id)
    
    if not os.path.exists(paths["epub"]):
        raise HTTPException(status_code=404, detail="Book not found")
    
    try:
        # Initialize term extractor
        config = TermExtractionConfig()
        extractor = TermExtractor(config)
        
        # Extract terms
        terms_dict = extractor.extract_from_epub(paths["epub"])
        
        # Save to CSV
        CSVHandler.save_terms(terms_dict, paths["terms"])
        
        # Calculate statistics
        total_terms = sum(len(terms) for terms in terms_dict.values())
        terms_by_label = {label: len(terms) for label, terms in terms_dict.items()}
        
        # Prepare terms list for response (all terms, frontend will limit display)
        terms_list = []
        for label, terms in terms_dict.items():
            for term_text in terms:  # terms is a Set[str]
                terms_list.append({
                    "text": term_text,
                    "label": label,
                    "normalized": None
                })
        
        return TermExtractionResponse(
            book_id=request.book_id,
            terms_file=paths["terms"],
            total_terms=total_terms,
            terms_by_label=terms_by_label,
            terms=terms_list
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Term extraction failed: {str(e)}")


@app.post("/api/translate-terms", response_model=TaskStatusResponse)
async def translate_terms(request: TermTranslationRequest, background_tasks: BackgroundTasks):
    """
    Translate extracted terms (background task).
    
    Args:
        request: TermTranslationRequest with configuration
        background_tasks: FastAPI background tasks
        
    Returns:
        TaskStatusResponse with task_id for tracking
    """
    paths = get_book_paths(request.book_id)
    
    if not os.path.exists(paths["terms"]):
        raise HTTPException(status_code=404, detail="Terms file not found. Please extract terms first.")
    
    # Generate task ID
    task_id = str(uuid.uuid4())
    
    # Create background task
    async def translate_task():
        try:
            update_task_status(task_id, "running", 0.0, "Starting translation...")
            
            # Load configuration
            llm_config = LLMConfig(
                model=request.model or LLMConfig().model,
                api_key=request.api_key or LLMConfig().api_key,
                base_url=request.base_url or LLMConfig().base_url
            )
            
            translation_config = TranslationConfig(
                target_language=request.target_language or "中文",
                batch_size=request.batch_size or 20
            )
            
            # Initialize translator
            translator = TermTranslator(llm_config, translation_config)
            
            # Load terms
            terms = CSVHandler.load_terms(paths["terms"])
            update_task_status(task_id, "running", 0.1, f"Loaded {len(terms)} terms")
            
            # Translate terms with progress callback
            def progress_callback(current: int, total: int, message: str):
                progress = 0.1 + (current / total) * 0.8  # 10% - 90%
                update_task_status(task_id, "running", progress, message)
            
            # Run translation in a separate thread to avoid blocking the event loop
            translated_terms = await asyncio.to_thread(
                translator.translate_terms,
                terms,
                progress_callback=progress_callback
            )
            update_task_status(task_id, "running", 0.95, "Saving translations...")
            
            # Save translated terms
            CSVHandler.save_translations(translated_terms, paths["terms_translated"])
            
            update_task_status(
                task_id, "completed", 1.0, 
                "Translation completed",
                result={
                    "translated_file": paths["terms_translated"],
                    "total_translated": len(translated_terms)
                }
            )
        
        except Exception as e:
            error_msg = f"Term translation failed: {str(e)}"
            print(f"[Task {task_id[:8]}] ERROR: {error_msg}")
            import traceback
            traceback.print_exc()
            update_task_status(task_id, "failed", error=error_msg)
    
    # Initialize task status BEFORE adding to background tasks
    update_task_status(task_id, "pending", 0.0, "Task queued")
    
    # Add to background tasks
    background_tasks.add_task(translate_task)
    
    return TaskStatusResponse(
        task_id=task_id,
        status="pending",
        progress=0.0,
        message="Translation task started"
    )


@app.post("/api/translate-book", response_model=TaskStatusResponse)
async def translate_book(request: BookTranslationRequest, background_tasks: BackgroundTasks):
    """
    Translate entire book (background task).
    
    Args:
        request: BookTranslationRequest with configuration
        background_tasks: FastAPI background tasks
        
    Returns:
        TaskStatusResponse with task_id for tracking
    """
    paths = get_book_paths(request.book_id)
    
    if not os.path.exists(paths["epub"]):
        raise HTTPException(status_code=404, detail="Book not found")
    
    # Generate task ID
    task_id = str(uuid.uuid4())
    
    # Create background task
    async def translation_task():
        try:
            update_task_status(task_id, "running", 0.0, "Initializing translation...")
            
            # Load configuration
            llm_config = LLMConfig(
                model=request.model or LLMConfig().model,
                api_key=request.api_key or LLMConfig().api_key,
                base_url=request.base_url or LLMConfig().base_url
            )
            
            embed_config = EmbeddingConfig(
                model=request.embedding_model or EmbeddingConfig().model,
                api_key=request.api_key or EmbeddingConfig().api_key,
                base_url=request.base_url or EmbeddingConfig().base_url
            )
            
            # Get book-specific data directories
            book_data = get_book_data_dir(request.book_id)
            
            translation_config = TranslationConfig(
                target_language=request.target_language or "中文",
                chroma_dir=book_data["chroma_dir"],
                cache_dir=book_data["cache_dir"],
                progress_file=book_data["progress_file"],
                context_file=book_data["context_file"]
            )
            
            # Initialize translator
            translator = EPUBTranslator(
                llm_config=llm_config,
                embed_config=embed_config,
                translation_config=translation_config
            )
            
            # Load glossary if provided
            glossary_file = request.glossary_file or paths["terms_translated"]
            if request.use_rag and os.path.exists(glossary_file):
                translator.translator.load_glossary(glossary_file)
                update_task_status(task_id, "running", 0.05, "Glossary loaded")
            
            # Translate book with progress callback
            def progress_callback(current: int, total: int, message: str):
                if total > 0:
                    progress = 0.05 + (current / total) * 0.9  # 5% - 95%
                    update_task_status(task_id, "running", progress, message)
            
            # Run translation in a separate thread to avoid blocking the event loop
            output_path = await asyncio.to_thread(
                translator.translate_epub,
                paths["epub"],
                paths["translated_epub"],
                glossary_file if request.use_rag and os.path.exists(glossary_file) else None,
                None,  # max_chapters
                request.chapter_indices,
                progress_callback
            )
            
            update_task_status(
                task_id, "completed", 1.0,
                "Translation completed successfully",
                result={
                    "output_file": output_path,
                    "book_id": request.book_id
                }
            )
        
        except Exception as e:
            error_msg = f"Translation failed: {str(e)}"
            print(f"[Task {task_id[:8]}] ERROR: {error_msg}")
            import traceback
            traceback.print_exc()
            update_task_status(task_id, "failed", error=error_msg)
    
    # Initialize task status BEFORE adding to background tasks
    update_task_status(task_id, "pending", 0.0, "Task queued")
    
    # Add to background tasks
    background_tasks.add_task(translation_task)
    
    return TaskStatusResponse(
        task_id=task_id,
        status="pending",
        progress=0.0,
        message="Translation task started"
    )


@app.get("/api/task/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(task_id: str):
    """
    Get background task status.
    
    Args:
        task_id: Task identifier
        
    Returns:
        TaskStatusResponse with current task status
    """
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task_info = tasks[task_id]
    return TaskStatusResponse(
        task_id=task_id,
        status=task_info["status"],
        progress=task_info.get("progress"),
        message=task_info.get("message"),
        result=task_info.get("result"),
        error=task_info.get("error")
    )


@app.get("/api/progress/{book_id}", response_model=TranslationProgressResponse)
async def get_progress(book_id: str):
    """
    Get translation progress for a book.
    
    Args:
        book_id: Book identifier
        
    Returns:
        TranslationProgressResponse with progress information
    """
    paths = get_book_paths(book_id)
    
    if not os.path.exists(paths["progress"]):
        raise HTTPException(status_code=404, detail="No progress information found")
    
    try:
        progress_mgr = ProgressManager(paths["progress"])
        progress = progress_mgr.load()
        
        return TranslationProgressResponse(
            book_id=book_id,
            total_chapters=progress.total_chapters,
            translated_chapters=len(progress.translated_chapters),
            current_chapter=progress.last_chapter,
            completion_percentage=progress.completion_percentage,
            status="completed" if progress.completion_percentage == 100 else "in_progress",
            failed_chapters=progress.failed_chapters
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load progress: {str(e)}")


@app.get("/api/download/{book_id}/{file_type}")
async def download_file(book_id: str, file_type: str):
    """
    Download files (translated book, terms, etc.).
    
    Args:
        book_id: Book identifier
        file_type: Type of file (translated_epub, terms, terms_translated)
        
    Returns:
        File download response
    """
    paths = get_book_paths(book_id)
    
    file_map = {
        "translated_epub": (paths["translated_epub"], "application/epub+zip"),
        "terms": (paths["terms"], "text/csv"),
        "terms_translated": (paths["terms_translated"], "text/csv"),
    }
    
    if file_type not in file_map:
        raise HTTPException(status_code=400, detail="Invalid file type")
    
    file_path, media_type = file_map[file_type]
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    filename = os.path.basename(file_path)
    return FileResponse(
        path=file_path,
        media_type=media_type,
        filename=filename
    )


@app.delete("/api/book/{book_id}")
async def delete_book(book_id: str):
    """
    Delete all files associated with a book.
    
    Args:
        book_id: Book identifier
        
    Returns:
        Success message
    """
    paths = get_book_paths(book_id)
    deleted_files = []
    
    for path in paths.values():
        if os.path.exists(path):
            try:
                os.remove(path)
                deleted_files.append(path)
            except Exception as e:
                print(f"Failed to delete {path}: {e}")
    
    # Clean up book data directory (chroma_db, cache, progress, context, etc.)
    book_data = get_book_data_dir(book_id)
    book_base_dir = book_data["base_dir"]
    if os.path.exists(book_base_dir):
        import shutil
        shutil.rmtree(book_base_dir)
        print(f"Deleted book data directory: {book_base_dir}")
    
    return {
        "message": "Book deleted successfully",
        "deleted_files": len(deleted_files)
    }


# ============================================================================
# Health Check
# ============================================================================

@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }


# ============================================================================
# Static Files Hosting (Production)
# ============================================================================

# Serve frontend static files (only if dist exists)
DIST_DIR = Path(__file__).parent.parent.parent / "frontend" / "dist"

if DIST_DIR.exists():
    # Mount static assets (CSS, JS, images, etc.)
    assets_dir = DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")
        print(f"✅ Mounted static assets from: {assets_dir}")
    
    # Catch-all route: Serve index.html for all non-API routes (SPA support)
    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        """
        Serve the SPA for all non-API routes.
        This enables Vue Router's HTML5 history mode in production.
        """
        index_file = DIST_DIR / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
        raise HTTPException(status_code=404, detail="Frontend not built. Run 'npm run build' first.")
    
    print(f"✅ Frontend static files enabled from: {DIST_DIR}")
else:
    print(f"ℹ️  Frontend dist not found. Run 'npm run build' to enable static file hosting.")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
