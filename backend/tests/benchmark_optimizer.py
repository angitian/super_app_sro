import asyncio
import time
import os
import pandas as pd
from dotenv import load_dotenv
from backend.core.ai.base_service import AIService
from backend.plugins.research.extractor import ResearchExtractor, PDFService
from backend.core.database.repository import Repository

async def run_benchmark():
    # 1. Load Environment & Config
    load_dotenv()
    API_KEY = os.getenv("GEMINI_API_KEY")
    if not API_KEY:
        print("❌ ไม่พบ GEMINI_API_KEY ใน .env")
        return

    # 2. Setup Data (ใช้ไฟล์จริงจากโฟลเดอร์ data/raw_files)
    pdf_service = PDFService()
    raw_folder = "data/raw_files"
    
    # ดึงไฟล์แรกที่เจอในโฟลเดอร์มาทดสอบ
    pdf_files = [f for f in os.listdir(raw_folder) if f.endswith(".pdf")]
    if not pdf_files:
        print(f"❌ ไม่พบไฟล์ PDF ใน {raw_folder} สำหรับการทดสอบ")
        return
    
    test_path = os.path.join(raw_folder, pdf_files[0])
    print(f"📖 กำลังโหลดไฟล์ทดสอบ: {test_path}")
    TEST_TEXT = pdf_service.read_pdf_text(test_path)
    
    if len(TEST_TEXT) < 5000:
        print("⚠️ ข้อความสั้นเกินไป ผลการทดสอบอาจไม่แม่นยำ")

    # 3. Setup Services
    ai_service = AIService(api_key=API_KEY)
    repo = CoreRepository()
    
    # ชุดค่าที่เราต้องการทดสอบ (Chunk Size)
    test_sizes = [2000, 4000, 8000, 12000, 16000, 20000]
    results = []

    print(f"🚀 เริ่มการทดสอบความแม่นยำและความเร็ว (Gemini 2.0 Flash)")
    
    for size in test_sizes:
        print(f"\n📊 ทดสอบ Chunk Size: {size} chars...")
        extractor = ResearchExtractor(repo, max_chars=size)
        chunks = extractor.chunk_text(TEST_TEXT)
        
        # กรอง Chunk ว่างออก
        chunks = [c for c in chunks if len(c.strip()) > 10]
        
        start_time = time.time()
        total_sros = 0
        success_chunks = 0
        total_prompt_tokens = 0
        total_completion_tokens = 0
        errors = 0

        # ทดสอบสกัด 3 Chunk แรกของแต่ละ Size
        test_chunks = chunks[:3]
        if not test_chunks:
            print(f"⚠️ Chunk Size {size} ใหญ่เกินไปสำหรับไฟล์นี้ ข้ามการทดสอบ")
            continue

        for chunk in test_chunks:
            # ใช้ prompt สั้นๆ เพื่อประหยัด แต่คงรูปแบบจริง
            content, usage = await ai_service.process_with_prompt(
                system_prompt="Extract SRO (Subject, Relation, Object) as JSON list. Focus on agricultural research facts.",
                user_content=chunk
            )
            
            if content:
                try:
                    import json
                    cleaned_json = extractor._repair_json_string(content)
                    data = json.loads(cleaned_json)
                    if isinstance(data, list):
                        total_sros += len(data)
                    else:
                        total_sros += 1
                    success_chunks += 1
                except Exception as e:
                    errors += 1
                
                if usage:
                    total_prompt_tokens += usage.prompt_token_count
                    total_completion_tokens += usage.candidates_token_count

        elapsed = time.time() - start_time
        total_attempts = success_chunks + errors

        if total_attempts > 0:
            results.append({
                "Chunk_Size": size,
                "Avg_SROs": round(total_sros / success_chunks, 2) if success_chunks > 0 else 0,
                "SRO_Density_1k": round((total_sros / (size * success_chunks)) * 1000, 2) if success_chunks > 0 else 0,
                "Avg_Time_s": round(elapsed / total_attempts, 2),
                "Avg_Out_Tokens": round(total_completion_tokens / success_chunks, 2) if success_chunks > 0 else 0,
                "Success_Rate": f"{(success_chunks / total_attempts) * 100}%",
                "Efficiency_Score": round(total_sros / elapsed, 2) if elapsed > 0 else 0
            })

    # 4. สรุปผลเป็นตาราง
    if results:
        df = pd.DataFrame(results)
        print("\n--- ผลการทดสอบ (Final Benchmark Results) ---")
        print(df.to_string(index=False))
        
        best_row = df.loc[df['Efficiency_Score'].idxmax()]
        print(f"\n✅ จุดตัดที่เหมาะสมที่สุด (Recommended): Chunk Size = {best_row['Chunk_Size']}")
        print(f"💡 เพราะให้ประสิทธิภาพสูงสุดที่ {best_row['Efficiency_Score']} SRO/วินาที")
        print(f"⚠️ ตรวจสอบ 'Avg_Out_Tokens' ไม่ควรเกิน 8000 เพื่อไม่ให้ข้อมูลถูกตัด")
    else:
        print("❌ ไม่สามารถรวบรวมผลการทดสอบได้")

if __name__ == "__main__":
    asyncio.run(run_benchmark())