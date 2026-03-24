# backend/core/logic/utils/text_splitter.py

import re
from typing import List
import logging

logger = logging.getLogger("TextSplitter")

class TextSplitter:
    """
    A dedicated class for splitting a long text into smaller, manageable chunks.
    The logic is based on splitting by paragraphs first, then combining them
    up to a specified character limit.
    """
    def __init__(self, chunk_size: int = 1500, chunk_overlap: int = 300):
        """
        Initializes the TextSplitter.

        Args:
            chunk_size: The maximum character length for each chunk.
            chunk_overlap: The number of characters to overlap between chunks
                           (Note: current logic does not implement overlap yet).
        """
        if chunk_size <= 0:
            raise ValueError("chunk_size must be a positive integer.")
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def split_text(self, text: str) -> List[str]:
        """
        Splits a text into chunks based on paragraphs, respecting the chunk_size.
        This logic is migrated from the original PDFService.chunk_text method.
        """
        if not text:
            return []

        # 1. Clean up multiple consecutive newlines into a standard double newline.
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        """หั่นเนื้อหาเป็นก้อนเล็กลง เพื่อให้ AI สกัด P-Value ได้แม่นยำขึ้น"""
        paragraphs = text.split('\n\n')
        
        chunks = []
        current_chunk = ""

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            # 3. If adding the new paragraph (plus a separator) doesn't exceed the max size,
            #    append it to the current chunk.
            if len(current_chunk) + len(para) + 2 <= self.chunk_size:
                current_chunk += para + "\n\n"
            else:
                # 4. If the current chunk has content, it's complete. Save it.
                if current_chunk:
                    chunks.append(current_chunk.strip())
                
                # 5. Start a new chunk with the current paragraph.
                # A more advanced version would handle cases where a single paragraph
                # is larger than the chunk_size.
                if len(para) > self.chunk_size:
                    logger.warning(f"A single paragraph with {len(para)} chars "
                                   f"is larger than chunk_size {self.chunk_size}. "
                                   "It will be stored as a single oversized chunk.")
                
                current_chunk = para + "\n\n"

        # 6. Don't forget to add the last remaining chunk after the loop finishes.
        if current_chunk:
            chunks.append(current_chunk.strip())
            
        return chunks
