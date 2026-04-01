#!/usr/bin/env python3
"""
Migration Script: Move metadata from sources.metadata_json to res_papers table
Author: SRO System
Date: 2026-03-25
"""

import json
import logging
from datetime import datetime
from backend.core.database.connection import DBConnection

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def migrate_metadata_to_res_papers():
    """Migrate metadata from sources.metadata_json to res_papers table"""
    
    logger.info("🚀 Starting metadata migration...")
    
    try:
        # Connect to master_vault.db
        db = DBConnection()
        
        with db.get_connection() as conn:
            # 1. Get sources with metadata (ID 1001-1003)
            logger.info("📥 Fetching sources with metadata...")
            cursor = conn.execute("""
                SELECT id, filename, metadata_json, project_id, user_id 
                FROM sources 
                WHERE id IN (1001, 1002, 1003) AND metadata_json IS NOT NULL
            """)
            
            sources = cursor.fetchall()
            logger.info(f"📊 Found {len(sources)} sources with metadata")
            
            # 2. Process each source
            migrated_count = 0
            for source in sources:
                try:
                    source_id = source['id']
                    filename = source['filename']
                    metadata_json = source['metadata_json']
                    # project_id and user_id are not needed for current schema
                    
                    logger.info(f"🔄 Processing source {source_id}: {filename}")
                    
                    # Parse metadata JSON
                    if isinstance(metadata_json, str):
                        metadata = json.loads(metadata_json)
                    else:
                        metadata = metadata_json
                    
                    # Extract ai_metadata
                    ai_metadata = metadata.get('ai_metadata', {})
                    
                    # Map fields to res_papers structure
                    title = ai_metadata.get('title', f'Untitled Paper {source_id}')
                    authors = json.dumps(ai_metadata.get('authors', []))
                    abstract = ai_metadata.get('abstract', '')
                    publication_year = ai_metadata.get('publication_year', None)
                    journal = ai_metadata.get('journal', None)
                    doi = ai_metadata.get('doi', None)
                    # keywords and paper_type are not used in current schema
                    
                    # Insert into res_papers (matching actual schema)
                    insert_query = """
                        INSERT OR REPLACE INTO res_papers (
                            source_id, file_hash, title, authors, 
                            publication_year, journal_name, doi, 
                            volume, issue, pages, citation_count,
                            journal_impact_factor, abstract, status, processing_log
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """
                    
                    cursor.execute(insert_query, (
                        source_id,
                        f'migration_{source_id}',  # file_hash
                        title,
                        authors,
                        publication_year,
                        journal,  # journal_name
                        doi,
                        None,  # volume
                        None,  # issue
                        None,  # pages
                        0,  # citation_count
                        0.0,  # journal_impact_factor
                        abstract,
                        'migrated',  # status
                        f'Migrated from sources.metadata_json on {datetime.now().isoformat()}'  # processing_log
                    ))
                    
                    migrated_count += 1
                    logger.info(f"✅ Migrated source {source_id}: {title}")
                    
                except Exception as e:
                    logger.error(f"❌ Error processing source {source_id}: {e}")
                    continue
            
            # 3. Clean mock data
            logger.info("🧹 Cleaning mock data...")
            
            # Delete mock sources (999, 1000, 1)
            cursor.execute("DELETE FROM sources WHERE id IN (999, 1000, 1)")
            deleted_sources = cursor.rowcount
            logger.info(f"🗑️ Deleted {deleted_sources} mock sources")
            
            # Delete mock chunks (source_id 1)
            cursor.execute("DELETE FROM res_chunks WHERE source_id = 1")
            deleted_chunks = cursor.rowcount
            logger.info(f"🗑️ Deleted {deleted_chunks} mock chunks")
            
            # Delete mock experimental context (source_id 999, 1000, 1)
            cursor.execute("DELETE FROM res_experimental_context WHERE source_id IN (999, 1000, 1)")
            deleted_exp = cursor.rowcount
            logger.info(f"🗑️ Deleted {deleted_exp} mock experimental context")
            
            # 4. Commit changes
            conn.commit()
            logger.info(f"💾 Migration completed successfully!")
            logger.info(f"📈 Summary: {migrated_count} sources migrated, {deleted_sources} sources deleted, {deleted_chunks} chunks deleted")
            
            # 5. Verify results
            cursor = conn.execute("SELECT COUNT(*) as count FROM res_papers")
            papers_count = cursor.fetchone()['count']
            logger.info(f"✅ res_papers now has {papers_count} rows")
            
            return True
            
    except Exception as e:
        logger.error(f"❌ Migration failed: {e}")
        return False

def main():
    """Main execution function"""
    logger.info("🎯 Starting Metadata Migration Script")
    
    success = migrate_metadata_to_res_papers()
    
    if success:
        logger.info("🎉 Migration completed successfully!")
    else:
        logger.error("💥 Migration failed!")
        exit(1)

if __name__ == "__main__":
    main()
