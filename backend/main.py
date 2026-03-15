import asyncio
#from asyncio import tasks
import os
import logging
from dotenv import load_dotenv
from types import SimpleNamespace

# --- 🔌 Import Infrastructure & Utils ---

from backend.core.database.db_seeder import DBSeeder
from backend.core.ai.base_service import AIService 
from backend.core.logic.utils.folder_scanner import FolderScanner
from backend.core.logic.utils.payload_handler import PayloadHandler
from backend.plugins.research.prompts import SRO_EXTRACT_PROMPT

# --- 🚀 Phase 1 & 2: Industrial Extraction Services ---
from backend.core.logic.utils.pdf_service import PDFService
from backend.core.ai.service.extractor import SROExtractor
from backend.core.ai.service.embedder import EntityEmbedder
from backend.plugins.research.citation_manager import CitationManager

# --- 🧠 Phase 3: Deep Intelligence & Refinement (เรียกคืนมาครบชุด) ---
from backend.core.logic.standardizer.standardizer import EntityStandardizer 
from backend.core.logic.scoring.risk_classifier import RiskClassifier
from backend.core.logic.graph.service import GraphService
from backend.core.logic.clustering.mapper import ClusteringMapper 

# --- 📊 Phase 4: Synthesis & Output ---
from backend.core.logic.synthesis.engine import SynthesisEngine 
from backend.core.logic.synthesis.reporter import SynthesisReporter

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("MainPipeline")

async def main():
    # 0. เตรียมสภาพแวดล้อม
    import hashlib
    load_dotenv()

    from backend.core.database.connection import db_manager
    from backend.core.database.repository import MasterRepository

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.error("❌ ไม่พบ GEMINI_API_KEY ในระบบ")
        return

    # --- 🟢 Phase 0: Database Seeding ---
    logger.info("🛠️ [Phase 0] กำลังตรวจสอบโครงสร้าง Master Vault...")
    # เปลี่ยนชื่อไฟล์ให้ตรงกับระบบใหม่
    master_db_path = "data/master_vault.db" 
    seeder_master = DBSeeder(db_path=master_db_path)
    seeder_master.seed_initial_data()

    # --- 📂 1. Scan Files & Load Context (ย้ายขึ้นมาลำดับแรก) ---
    # 1.1 สแกนโฟลเดอร์เพื่ออัปเดต job_ticket.json อัตโนมัติ
    raw_folder = "data/raw_files"
    scanner = FolderScanner(raw_folder)
    # ระบบจะเจน job_ticket.json ให้อัตโนมัติในขั้นตอนนี้
    files_to_process = scanner.scan(project_id=1, user_id=1) 

    # --- 📂 1.2 โหลดข้อมูลที่สแกนเสร็จแล้วจาก Job Ticket ---
    job_ticket_path = "job_ticket.json"
    
    import json # มั่นใจว่ามีการ import json ไว้ที่ด้านบนของไฟล์ด้วย
    
    try:
        with open(job_ticket_path, "r", encoding="utf-8") as f:
            job_data = json.load(f)
    except Exception as e:
        logger.error(f"❌ ไม่สามารถอ่านไฟล์ job_ticket.json: {e}")
        return

    # ตรวจสอบว่า job_data ไม่เป็น None และมีข้อมูล
    if not job_data or not isinstance(job_data, dict):
        logger.error("❌ ข้อมูลใน job_ticket.json ไม่ถูกต้องหรือว่างเปล่า")
        return
    
    # ดึงค่า Metadata
    metadata = job_data.get("metadata", {})
    current_user_id = metadata.get("user_id", 1)
    current_project_id = metadata.get("project_id", 1)
    # ใน job_ticket.json ใช้คีย์ "tasks" สำหรับรายการไฟล์
    tasks_list = job_data.get("tasks", []) 

    # สร้าง ctx_obj สำหรับส่งต่อให้ระบบ Intelligence
    ctx_obj = SimpleNamespace(
        user_id=current_user_id,
        project_id=current_project_id,
        total_files=len(tasks_list)
    )

    # ✅ เพิ่มตรงนี้: เตรียม User Vault (Data Isolation)
    # เพื่อให้ตาราง sources, knowledge_graph ฯลฯ ถูกสร้างในไฟล์ user_x.db ของคนนั้น
    user_db_path = f"data/users/user_{current_user_id}.db"
    os.makedirs("data/users", exist_ok=True)

    logger.info(f"🛠️ [Phase 0.2] กำลังเตรียมโครงสร้างฐานข้อมูลสำหรับ User: {current_user_id}")

    # 🔐 1. คำนวณกุญแจ User Key ให้ตรงกับ Logic ใน connection.py 
    master_key = os.getenv("SRO_MASTER_KEY")
    try:
        user_seed = f"{master_key}:{current_user_id}".encode()
        user_hashed_key = hashlib.sha256(user_seed).hexdigest()
        os.environ["SRO_MASTER_KEY"] = user_hashed_key 

        seeder_user = DBSeeder(db_path=user_db_path)
        seeder_user.seed_initial_data()
    finally:
        # 🔄 คืนค่า Master Key เดิมเสมอไม่ว่าจะเกิด Error หรือไม่
        os.environ["SRO_MASTER_KEY"] = master_key

    # 🛡️ 2. ตั้งค่า ENV ชั่วคราวเพื่อให้ Seeder ใช้กุญแจที่ถูกสับเปลี่ยนแล้ว 
    os.environ["SRO_MASTER_KEY"] = user_hashed_key 

    # 🏗️ 3. สั่ง Seed ข้อมูลด้วยกุญแจ User 
    seeder_user = DBSeeder(db_path=user_db_path)
    seeder_user.seed_initial_data()

    # 🔄 4. คืนค่า Master Key เดิมหลัง Seed เสร็จ เพื่อให้ระบบส่วนอื่นเข้าถึง Master Vault ได้ 
    os.environ["SRO_MASTER_KEY"] = master_key

    # --- 🏗️ 2. Setup Core Services ---
    ai_service = AIService(api_key=api_key)
    
    # ตรวจสอบสุขภาพ AI ก่อนเริ่มงาน (ย้ายไปอยู่ใน Class AIService แล้ว)
    if not await ai_service.check_health():
        return

    # ✅ ส่ง current_user_id เพื่อแยก Database รายคน
    repo = MasterRepository(db_manager, user_id=current_user_id) 
    repo.storage.ai_service = ai_service
    pdf_svc = PDFService() 

    logger.info(f"🌟 [System Start] Project: {ctx_obj.project_id} | พบไฟล์: {len(files_to_process)}")

    # --- 📑 Phase 1: Job Registration & Metadata (Parallel Version) ---
    logger.info(f"📂 [Phase 1] กำลังลงทะเบียนงานและสกัด Metadata...")
    citation_mgr = CitationManager(ai_service=ai_service, repo=repo)

    async def process_file_task(file_info):
        try:
            # ✅ จุดที่ 1: ตรวจสอบก่อนว่าไฟล์นี้เคยลงทะเบียนและสกัด Metadata หรือยัง
            file_hash = pdf_svc._generate_hash(file_info["full_path"])
            existing_source = await repo.storage.find_source_by_hash(ctx_obj.project_id, file_hash)
            
            if existing_source:
                source_id = existing_source['id']
                # ถ้าสถานะเป็น metadata_ready หรือ completed แล้ว ให้ข้ามไปเลย
                if existing_source['status'] in ['metadata_ready', 'completed']:
                    logger.info(f"⏭️ [Skip Phase 1] Source {source_id} Metadata is already ready.")
                    return source_id
            
            # --- เริ่มกระบวนการปกติถ้ายังไม่เคยทำ ---
            job_data = pdf_svc.get_job_summary(file_info["full_path"], ctx_obj.project_id)
            source_id = await repo.storage.save_source(job_data, first_page_text=job_data.get("first_page_text", "")) 
            
            if not source_id: return None

            # ✅ จุดที่ 2: เช็คซ้ำในระดับ Citation เพื่อความชัวร์ (ลด Redundant AI Calls)
            await citation_mgr.process_paper_metadata(source_id, file_info["full_path"])
            # หมายเหตุ: ใน process_paper_metadata ควรมี Logic เช็คตาราง res_bibliography ภายในด้วย
            
            await repo.storage.update_source_status(source_id, 'metadata_ready')
            return source_id
        except Exception as e:
            logger.error(f"❌ ไฟล์ {file_info['filename']} ขัดข้อง: {e}")
            return None

    # รันขนาน Phase 1
    tasks = [process_file_task(f) for f in files_to_process]
    results = await asyncio.gather(*tasks)

    active_sources = [r for r in results if r is not None]
    logger.info(f"✅ สกัด Metadata สำเร็จ {len(active_sources)} จาก {len(files_to_process)} ไฟล์")

   # --- 📑 Phase 2: Recursive SRO Extraction (v.6.0 Robust Loop) ---
    logger.info(f"🚀 [Phase 2] เริ่มกระบวนการสกัดความรู้แบบ Recursive...")
    
    retry_count = 0
    max_retries = 3 # กำหนดรอบการหั่นย่อยสูงสุด (1500 -> 750 -> 375 chars)
    plugin_prompt = SRO_EXTRACT_PROMPT 

    while retry_count < max_retries:
        # 🔍 ดึงงานที่ค้าง (รวมถึง chunks ที่เพิ่งถูกหั่นย่อยออกมาจากรอบที่แล้ว)
        pending_chunks = await repo.storage.get_pending_chunks(ctx_obj.project_id)
        
        if not pending_chunks:
            if retry_count == 0:
                logger.info("⏭️ [Skip Phase 2] No pending chunks for extraction.")
            else:
                logger.info(f"✨ [Phase 2] สกัดข้อมูลครบถ้วนทุก Chunk ในรอบที่ {retry_count}")
            break
            
        logger.info(f"🔄 [Cycle {retry_count + 1}] กำลังประมวลผล {len(pending_chunks)} chunks...")
        
        # สร้าง extractor และสั่งประมวลผลขนาน
        extractor = SROExtractor(repo=repo, ai_service=ai_service, max_concurrency=5)
        await extractor.process_project(ctx_obj.project_id, plugin_prompt)
        
        # เพิ่มรอบการ Retry เพื่อเตรียมตรวจสอบก้อนที่อาจถูก split ในรอบที่ผ่านมา
        retry_count += 1
        
    if retry_count >= max_retries:
        logger.warning(f"⚠️ [Phase 2] สิ้นสุดการรันเนื่องจากชนเพดาน Retry ({max_retries} รอบ) อาจมีบาง Chunk ที่ซับซ้อนเกินไป")

    # --- 🧹 Phase 3: Intelligence Refinement (v.6.0.5 Optimized Order) ---

    logger.info("🧹 [Phase 3.1] Standardization (Entity Resolution)...")
    # ขั้นตอนนี้สำคัญที่สุดในการลดจำนวนโหนดที่ซ้ำซ้อนเพื่อให้ Graph เชื่อมกัน
    await EntityStandardizer(repo=repo, ai_service=ai_service).standardize_project_entities(ctx_obj)

    logger.info("🔮 [Phase 3.2] Vector Embeddings (Spatial Intelligence)...")
    # ✅ ย้ายขึ้นมาทำก่อน เพื่อให้โหนดมีพิกัดสำหรับ Clustering และ Graph Discovery
    await EntityEmbedder(repo=repo, ai_service=ai_service).process_pending_entities(ctx_obj.project_id)

    logger.info("⚖️ [Phase 3.3] Reliability Analysis (Confidence Scoring)...")
    # ประเมิน p-value และ n-value ที่เราสกัดมาอย่างดี
    classifier = RiskClassifier(repo=repo, ai_service=ai_service)
    await classifier.analyze_project_reliability(ctx_obj.project_id)

    logger.info("🔗 [Phase 3.4] Causal & Graph Mapping (Link Discovery)...")
    # ค้นหาเส้นเชื่อมเหตุและผล (คราวนี้จะพบโหนดต้นน้ำ/ปลายน้ำมากขึ้นเพราะโหนดถูกยุบรวมแล้ว)
    graph_service = GraphService(repo=repo, ai_service=ai_service)
    await graph_service.identify_upstream_downstream(ctx_obj.project_id)

    logger.info("🧩 [Phase 3.5] Clustering & Insight Mapping...")
    # จัดกลุ่มเอนทิตีที่เกี่ยวข้องกันเพื่อหา Key Drivers
    await ClusteringMapper(repo=repo, ai_service=ai_service).map_related_insights(ctx_obj.project_id)
    
    # --- 🧠 Phase 4: Synthesis & Executive Report ---
    logger.info("🧠 [Phase 4] สังเคราะห์ปัญญาประดิษฐ์และออกรายงาน...")
    try:
        engine = SynthesisEngine(repo=repo, ai_service=ai_service)
        # มั่นใจว่า analyze_project_intelligence มีการดึงข้อมูลจาก Clusters มาใช้
        await engine.analyze_project_intelligence(ctx_obj)
        
        report_file = f"reports/report_project_{ctx_obj.project_id}.md"
        os.makedirs("reports", exist_ok=True)
        
        reporter = SynthesisReporter(repo=repo.insight)
        reporter.export_to_markdown(report_file, ctx_obj)
        
        logger.info(f"🏁 ภารกิจสำเร็จ! รายงานอยู่ที่: {os.path.abspath(report_file)}")
    except Exception as e:
        logger.error(f"❌ การสังเคราะห์รายงานล้มเหลว: {e}", exc_info=True)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 ระบบถูกหยุดโดยผู้ใช้")
    except Exception as e:
        logger.error(f"❌ ระบบขัดข้องรุนแรง: {e}", exc_info=True)