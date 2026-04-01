import asyncio
import os
import sys

# Add the project root to sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from backend.core.database.connection import db_manager
from backend.plugins.research.retrieval import ResearchRetrieval, ChatDepth

async def test_retrieval():
    print("🧪 Testing Research Retrieval after migration...")
    
    retrieval = ResearchRetrieval(db_manager=db_manager)
    source_ids = [1001, 1002, 1003]
    
    # Test Balanced Mode (uses c.page_number)
    print("\n🔍 Testing BALANCED mode retrieval...")
    try:
        chunks = await retrieval.get_context_chunks(source_ids, ChatDepth.BALANCED)
        print(f"✅ Successfully retrieved {len(chunks)} chunks in BALANCED mode.")
        if chunks:
            # Check for page_number
            print(f"📝 Sample chunk page_number: {chunks[0].get('page_number')}")
    except Exception as e:
        print(f"❌ BALANCED mode retrieval failed: {e}")

    # Test Deep Mode (uses c.page_number)
    print("\n🔍 Testing DEEP mode retrieval...")
    try:
        chunks = await retrieval.get_context_chunks(source_ids, ChatDepth.DEEP)
        print(f"✅ Successfully retrieved {len(chunks)} chunks in DEEP mode.")
    except Exception as e:
        print(f"❌ DEEP mode retrieval failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_retrieval())
