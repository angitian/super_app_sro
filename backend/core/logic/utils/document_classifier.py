import fitz  # PyMuPDF
import logging
from typing import List

logger = logging.getLogger("DocumentClassifier")

class DocumentClassifier:
    """
    Intelligently classifies a PDF document into predefined categories based on
    a quick analysis of its content (Tri-Point Scan).
    """

    def __init__(self):
        # Keywords to identify a full 5-chapter research/thesis paper
        self.THESIS_KEYWORDS = {
            "บทที่ 1", "บทนํา", "บทนำ",
            "บทที่ 2", "วรรณกรรมที่เกี่ยวข้อง", "ทฤษฎีและงานวิจัยที่เกี่ยวข้อง",
            "บทที่ 3", "วิธีดําเนินการวิจัย", "ระเบียบวิธีวิจัย",
            "บทที่ 4", "ผลการวิเคราะห์ข้อมูล",
            "บทที่ 5", "สรุปผล", "อภิปรายผล",
            "บรรณานุกรม", "กิตติกรรมประกาศ", "สารบัญ"
        }

        # Keywords to identify a standard research paper/article
        self.PAPER_KEYWORDS = {
            "abstract", "บทคัดย่อ",
            "introduction",
            "materials and methods", "methodology",
            "results", "discussion",
            "references", "เอกสารอ้างอิง"
        }

    def _extract_text_from_pages(self, doc: fitz.Document, page_numbers: List[int]) -> str:
        """Extracts and concatenates text from a list of page numbers."""
        text = ""
        for page_num in page_numbers:
            if 0 <= page_num < len(doc):
                page = doc[page_num]
                text += page.get_text("text").lower()
        return text

    def classify(self, pdf_path: str) -> str:
        """
        Classifies the PDF using the Tri-Point Scan strategy.

        Args:
            pdf_path: The file path to the PDF document.

        Returns:
            A string representing the document category:
            'full_research', 'research_paper', 'generic', or 'scanned_pdf'.
        """
        try:
            doc = fitz.open(pdf_path)
            total_pages = len(doc)

            # --- Tri-Point Scan ---
            # Define the three points: beginning, middle, and end.
            # We scan a few pages at each point to increase hit-rate.
            scan_pages = []
            scan_pages.extend(range(min(5, total_pages)))  # First 5 pages
            if total_pages > 10:
                middle_page = total_pages // 2
                scan_pages.extend(range(middle_page - 2, middle_page + 2)) # 5 pages in the middle
            if total_pages > 20:
                 # Last 5 pages (or fewer if doc is short)
                scan_pages.extend(range(max(5, total_pages - 5), total_pages))

            # Remove duplicate page numbers and extract text
            target_pages = sorted(list(set(scan_pages)))
            sample_text = self._extract_text_from_pages(doc, target_pages)
            doc.close()

            # --- Decision Logic ---

            # 1. Check for Scanned PDF first
            if len(sample_text.strip()) < 200: # Threshold for low text content
                logger.info(f"Classified as 'scanned_pdf' due to low text content ({len(sample_text.strip())} chars).")
                return 'scanned_pdf'

            # 2. Check for Full Research / Thesis
            thesis_hits = sum(1 for keyword in self.THESIS_KEYWORDS if keyword in sample_text)
            if thesis_hits >= 5: # Needs a higher threshold to be confident
                logger.info(f"Classified as 'full_research' with {thesis_hits} keyword hits.")
                return 'full_research'

            # 3. Check for Research Paper
            paper_hits = sum(1 for keyword in self.PAPER_KEYWORDS if keyword in sample_text)
            if paper_hits >= 3:
                logger.info(f"Classified as 'research_paper' with {paper_hits} keyword hits.")
                return 'research_paper'
            
            # 4. Fallback to Generic
            logger.info("Classified as 'generic' as no specific structure was detected.")
            return 'generic'

        except Exception as e:
            logger.error(f"Error classifying document at {pdf_path}: {e}", exc_info=True)
            return 'generic' # Default to generic on error