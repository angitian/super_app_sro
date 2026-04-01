#!/usr/bin/env python3
"""
Reset & Re-extract Script for Sources 1001-1003
Author: SRO System
Date: 2026-03-25
"""

import asyncio
import logging
from backend.core.database.connection import DBConnection
from backend.plugins.research.repository import ResearchRepository
from backend.core.logic.utils.pdf_service import PDFService
from backend.core.logic.utils.text_splitter import TextSplitter

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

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
            
            # Delete from res_experimental_context
            cursor.execute("DELETE FROM res_experimental_context WHERE source_id = ?", (source_id,))
            exp_deleted = cursor.rowcount
            
            # Reset source status
            cursor.execute("""
                UPDATE sources 
                SET status = 'uploaded', 
                    metadata_json = NULL,
                    last_processed_at = NULL
                WHERE id = ?
            """, (source_id,))
            
            logger.info(f"✅ Source {source_id} reset: {papers_deleted} papers, {chunks_deleted} chunks, {bib_deleted} bibliography, {exp_deleted} experimental")
        
        conn.commit()
        logger.info("💾 All changes committed")

async def reextract_sources(source_ids: list, user_id: int = 1):
    """Re-extract data for specific sources"""
    logger.info(f"🚀 Starting re-extraction for sources: {source_ids}")
    
    # Initialize services
    db = DBConnection(base_data_dir="data")
    pdf_service = PDFService()
    text_splitter = TextSplitter(chunk_size=1500)
    
    for source_id in source_ids:
        try:
            logger.info(f"📄 Processing source {source_id}")
            
            # Get source info
            with db.get_connection(user_id=user_id) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT id, filename, file_path FROM sources WHERE id = ?", (source_id,))
                source = cursor.fetchone()
                
                if not source:
                    logger.error(f"❌ Source {source_id} not found")
                    continue
            
            logger.info(f"📖 Reading PDF: {source[1]}")
            
            # Read PDF
            full_text = pdf_service.read_pdf_text(source[2])
            if not full_text:
                logger.error(f"❌ Failed to read PDF for source {source_id}")
                continue
            
            logger.info("✂️ Splitting text into chunks...")
            
            # Split into chunks
            chunks = text_splitter.split_text(full_text)
            logger.info(f"📦 Created {len(chunks)} chunks")
            
            # Save chunks to database
            repo = ResearchRepository(db, user_id)
            chunk_ids = []
            
            for i, chunk_text in enumerate(chunks):
                chunk_id = await repo.save_chunk(source_id, i, chunk_text)
                chunk_ids.append(chunk_id)
            
            logger.info(f"💾 Saved {len(chunk_ids)} chunks to database")
            
            logger.info("🧠 AI extraction would be performed here (not implemented)")
            logger.info(f"✅ Source {source_id} processing completed")
            
        except Exception as e:
            logger.error(f"❌ Error processing source {source_id}: {e}")
            import traceback
            traceback.print_exc()

async def main():
    """Main execution function"""
    logger.info("🎯 Starting Reset & Re-extract Process")
    
    # Sources to reset and re-extract
    source_ids = [1001, 1002, 1003]
    user_id = 1
    
    try:
        # Step 1: Reset data
        await reset_sources(source_ids, user_id)
        
        # Step 2: Re-extract data
        await reextract_sources(source_ids, user_id)
        
        logger.info("🎉 Reset & Re-extract completed successfully!")
        
    except Exception as e:
        logger.error(f"💥 Process failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)

if __name__ == "__main__":
    asyncio.run(main())
