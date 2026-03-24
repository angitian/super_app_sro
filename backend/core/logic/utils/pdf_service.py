# backend/core/logic/utils/pdf_service.py

import fitz  # PyMuPDF
import logging
import hashlib
from typing import List, Optional

logger = logging.getLogger("PDFService")

class PDFService:
    """
    [V2 - Refactored]
    A utility class focused *only* on interacting with PDF files.
    All text splitting (chunking) logic has been moved to TextSplitter.
    The large 'get_job_summary' method is now deprecated and its responsibilities
    are handled by the main pipeline and plugins.
    """

    def read_full_text(self, file_path: str) -> str:
        """
        Extracts all text content from a PDF file using PyMuPDF (fitz).
        This is the primary method plugins will use to get raw text.
        It concatenates text from all pages with a separator.
        """
        text = ""
        try:
            with fitz.open(file_path) as doc:
                for page_num, page in enumerate(doc):
                    # Using sort=True can help maintain reading order on complex layouts
                    page_text = page.get_text("text", sort=True) or ""
                    text += page_text + f"\n\n--- Page {page_num + 1} ---\n\n"
            return text.strip()
        except Exception as e:
            logger.error(f"❌ Failed to read full PDF text from '{file_path}': {e}", exc_info=True)
            return ""

    def read_text_from_pages(self, file_path: str, page_numbers: List[int]) -> str:
        """
        Extracts text only from a specific list of page numbers.
        This is highly useful for the DocumentClassifier's Tri-Point Scan.
        """
        text = ""
        try:
            with fitz.open(file_path) as doc:
                for page_num in page_numbers:
                    if 0 <= page_num < len(doc):
                        text += doc[page_num].get_text("text", sort=True) + "\n"
            return text.strip()
        except Exception as e:
            logger.error(f"❌ Failed to read specific pages from '{file_path}': {e}")
            return ""

    def get_page_count(self, file_path: str) -> int:
        """Quickly gets the total number of pages in a PDF."""
        try:
            with fitz.open(file_path) as doc:
                return doc.page_count
        except Exception as e:
            logger.error(f"❌ Failed to get page count from '{file_path}': {e}")
            return 0

    def convert_page_to_image(self, file_path: str, page_num: int, dpi: int = 200) -> Optional[bytes]:
        """
        Converts a single PDF page to a PNG image in memory.
        This is used by the VisionProcessor for scanned documents.
        """
        try:
            with fitz.open(file_path) as doc:
                if 0 <= page_num < len(doc):
                    page = doc[page_num]
                    pix = page.get_pixmap(dpi=dpi)
                    return pix.tobytes("png")
                else:
                    logger.warning(f"Page number {page_num} is out of bounds for '{file_path}'.")
                    return None
        except Exception as e:
            logger.error(f"❌ Failed to convert page {page_num} to image from '{file_path}': {e}")
            return None

    # Note: _generate_hash is intentionally removed from here.
    # The responsibility of creating a file hash belongs to the code
    # that first "discovers" or "receives" the file, which is the FolderScanner.
    # This keeps PDFService focused solely on reading PDF content.