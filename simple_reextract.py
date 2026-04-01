#!/usr/bin/env python3
"""
Simple Re-extract Script for Sources 1001-1003
Author: SRO System
Date: 2026-03-25
"""

import asyncio
import logging
import json
import os
import sys

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from backend.core.database.connection import DBConnection
from backend.plugins.research.extractor import ResearchExtractor
from backend.plugins.research.repository import ResearchRepository
from backend.core.logic.utils.pdf_service import PDFService
from backend.core.logic.utils.text_splitter import TextSplitter

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class MockAIService:
    """Mock AI service for testing"""
    def __init__(self):
        self.model_name = "mock-model"
    
    async def process_with_prompt(self, system_prompt, user_content):
        """Mock AI processing - return sample metadata"""
        if "metadata" in system_prompt.lower():
            return json.dumps({
                "title": "Sample Title from PDF",
                "authors": ["Author 1", "Author 2"],
                "publication_year": 2023,
                "journal_name": "Sample Journal",
                "doi": "10.1000/sample",
                "abstract": "This is a sample abstract extracted from the PDF content.",
                "keywords": ["keyword1", "keyword2", "keyword3"],
                "methodology": "Sample experimental methodology described in the paper.",
                "findings": "Key findings and results from the research study.",
                "conclusions": "Main conclusions and implications of the research.",
                "volume": "1",
                "issue": "1",
                "pages": "1-10",
                "journal_impact_factor": 2.5,
                "citation_count": 5,
                "organism": "Lactuca sativa",
                "study_type": "Experimental Study",
                "experimental_design": "Randomized Complete Block Design",
                "location": "Greenhouse"
            }), {"usage": {"prompt_tokens": 100, "completion_tokens": 50}}
        
        elif "bibliography" in system_prompt.lower():
            return json.dumps([
                {
                    "raw_text": "Sample reference 1",
                    "parsed": {"author": "Author A", "year": 2020, "title": "Sample Paper 1"}
                },
                {
                    "raw_text": "Sample reference 2", 
                    "parsed": {"author": "Author B", "year": 2021, "title": "Sample Paper 2"}
                }
            ]), {"usage": {"prompt_tokens": 50, "completion_tokens": 30}}
        
        return "{}", {"usage": {"prompt_tokens": 10, "completion_tokens": 10}}

async def reset_sources(source_ids: list, user_id: int = 1):
    """Reset data for specific sources"""
    logger.info(f"🔄 Resetting data for sources: {source_ids}")
    
    db = DBConnection(base_data_dir="data")
    
    with db.get_connection(user_id=user_id) as conn:
        cursor = conn.cursor()
        
        for source_id in source_ids:
            logger.info(f"🗑️ Clearing data for source {source_id}")
            
            # Delete from res_papers
            cursor.execute("DELETE FROM res_papers WHERE source_id = ?", (source_id,))
            papers_deleted = cursor.rowcount
            
            # Delete from res_chunks
            cursor.execute("DELETE FROM res_chunks WHERE source_id = ?", (source_id,))
            chunks_deleted = cursor.rowcount
            
            # Delete from res_bibliography
            cursor.execute("DELETE FROM res_bibliography WHERE source_id = ?", (source_id,))
            bib_deleted = cursor.rowcount
            
            # Reset source status
            cursor.execute("""
                UPDATE sources 
                SET status = 'uploaded', 
                    metadata_json = NULL,
                    last_processed_at = NULL
                WHERE id = ?
            """, (source_id,))
            
            logger.info(f"✅ Source {source_id} reset: {papers_deleted} papers, {chunks_deleted} chunks, {bib_deleted} bibliography")
        
        conn.commit()
        logger.info("💾 All changes committed")

async def simple_extract(source_id: int, user_id: int = 1):
    """Simple extraction for a single source"""
    logger.info(f"🚀 Starting extraction for source {source_id}")
    
    db = DBConnection(base_data_dir="data")
    pdf_service = PDFService()
    text_splitter = TextSplitter(chunk_size=1500)
    ai_service = MockAIService()
    repo = ResearchRepository(db, user_id)
    extractor = ResearchExtractor()
    
    try:
        # Get source info
        with db.get_connection(user_id=user_id) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, filename, file_path, file_hash FROM sources WHERE id = ?", (source_id,))
            source = cursor.fetchone()
            
            if not source:
                logger.error(f"❌ Source {source_id} not found")
                return False
        
        logger.info(f"📖 Reading PDF: {source[1]}")
        
        # Read PDF
        full_text = pdf_service.read_full_text(source[2])
        if not full_text:
            logger.error(f"❌ Failed to read PDF for source {source_id}")
            return False
        
        logger.info("✂️ Splitting text into chunks...")
        
        # Split into chunks
        chunks = text_splitter.split_text(full_text)
        logger.info(f"📦 Created {len(chunks)} chunks")
        
        # Save chunks to database
        chunk_ids = []
        for i, chunk_text in enumerate(chunks):
            chunk_id = await repo.save_chunk(source_id, i, chunk_text)
            chunk_ids.append(chunk_id)
        
        logger.info(f"💾 Saved {len(chunk_ids)} chunks to database")
        
        # Get chunks for extraction
        chunks_data = []
        with db.get_connection(user_id=user_id) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, chunk_text FROM res_chunks WHERE source_id = ? ORDER BY chunk_index", (source_id,))
            chunks_data = cursor.fetchall()
        
        # Extract metadata from first chunk
        logger.info("📋 Extracting metadata...")
        first_chunk_text = chunks_data[0][1]
        first_chunk_text = first_chunk_text.decode('utf-8', errors='ignore') if isinstance(first_chunk_text, bytes) else str(first_chunk_text)
        
        metadata = await extractor._extract_metadata(first_chunk_text, ai_service)
        
        if metadata:
            logger.info(f"✅ Extracted metadata: {list(metadata.keys())}")
            
            # Save to sources.metadata_json
            await repo.update_source_metadata(source_id, metadata)
            
            # Save to res_papers
            await repo.save_paper_metadata(source_id, source[3], metadata)
            
            logger.info("💾 Saved metadata to database")
        else:
            logger.warning("⚠️ No metadata extracted")
        
        # Extract bibliography from last chunk
        logger.info("📚 Extracting bibliography...")
        last_chunk_text = chunks_data[-1][1]
        last_chunk_text = last_chunk_text.decode('utf-8', errors='ignore') if isinstance(last_chunk_text, bytes) else str(last_chunk_text)
        
        bibliography = await extractor._extract_bibliography(last_chunk_text, ai_service)
        
        if bibliography:
            logger.info(f"✅ Extracted {len(bibliography)} bibliography entries")
            for ref in bibliography:
                await repo.save_bibliography(source_id, {
                    'raw_reference_text': ref.get('raw_text', ''),
                    'parsed_metadata_json': json.dumps(ref.get('parsed', {}))
                })
        else:
            logger.warning("⚠️ No bibliography extracted")
        
        logger.info(f"🎉 Extraction completed for source {source_id}")
        return True
        
    except Exception as e:
        logger.error(f"❌ Error extracting source {source_id}: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Main execution function"""
    logger.info("🎯 Starting Simple Re-extract Process")
    
    # Sources to reset and re-extract
    source_ids = [1001, 1002, 1003]
    user_id = 1
    
    try:
        # Step 1: Reset data
        await reset_sources(source_ids, user_id)
        
        # Step 2: Re-extract data
        for source_id in source_ids:
            success = await simple_extract(source_id, user_id)
            if not success:
                logger.error(f"❌ Failed to extract source {source_id}")
        
        logger.info("🎉 Simple re-extract completed!")
        
    except Exception as e:
        logger.error(f"💥 Process failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)

if __name__ == "__main__":
    asyncio.run(main())
