from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import logging
import re
from backend.core.database.connection import db_manager
from backend.core.ai.base_service import AIService

router = APIRouter(prefix="/chat", tags=["Chat"])
logger = logging.getLogger("ChatAPI")

# Lazy-initialized AI service
_ai_service: Optional[AIService] = None

def get_ai_service() -> AIService:
    global _ai_service
    if _ai_service is None:
        _ai_service = AIService(purpose="chat")
    return _ai_service


class ChatQuery(BaseModel):
    session_id: Optional[str] = Field(default=None)
    project_ids: Optional[List[int]] = Field(default=None)
    source_ids: Optional[List[int]] = Field(default=None)
    query: str = Field(..., min_length=1)
    user_id: int = Field(default=1)


class Citation(BaseModel):
    ref_id: int
    source_id: int
    filename: str
    chunk_id: int
    chunk_index: Optional[int] = None
    page_number: Optional[int] = None
    chunk_text: str
    project_name: Optional[str] = None


class ChatResponse(BaseModel):
    status: str = "success"
    answer: str
    citations: List[Citation] = []
    session_id: Optional[str] = None


SYSTEM_PROMPT = (
    "You are an expert research assistant. Answer the user's question using ONLY the\n"
    "provided EVIDENCE chunks. Each chunk is numbered like [1], [2], etc.\n"
    "Cite supporting evidence inline using the matching number, e.g. 'X improves Y [1].'\n"
    "Cite EVERY factual claim with at least one [N] reference. If multiple chunks support\n"
    "a claim, list each like [1][3]. Do NOT invent citations beyond the provided range.\n"
    "If the evidence is insufficient, say so honestly. Reply in the same language as the\n"
    "user's question. Output plain markdown text only \u2014 no JSON wrapper."
)


def _has_column(conn, table: str, column: str) -> bool:
    try:
        rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
        for r in rows:
            # PRAGMA returns: (cid, name, type, notnull, dflt_value, pk)
            try:
                name = r[1] if not isinstance(r, dict) else r.get("name")
            except Exception:
                name = None
            if name == column:
                return True
    except Exception:
        return False
    return False


def _row_to_dict(row, columns: List[str]) -> Dict[str, Any]:
    if isinstance(row, dict):
        return row
    try:
        return {k: row[k] for k in columns}
    except Exception:
        return dict(zip(columns, list(row)))


def _fetch_chunks_for_sources(source_ids: List[int]) -> List[Dict[str, Any]]:
    """Fetch chunks joined with source filename and project name.

    Returns ordered chunks (by source_id, chunk_index) limited to a safe context size.
    """
    if not source_ids:
        return []

    placeholders = ",".join(["?"] * len(source_ids))
    chunks: List[Dict[str, Any]] = []
    with db_manager.get_connection() as conn:
        has_page = _has_column(conn, "res_chunks", "page_number")
        page_select = "c.page_number" if has_page else "NULL AS page_number"

        sql = f"""
        SELECT c.id AS chunk_id, c.source_id, c.chunk_index, c.chunk_text,
               {page_select},
               s.filename, s.project_id,
               p.project_name
          FROM res_chunks c
          JOIN sources s ON s.id = c.source_id
          LEFT JOIN core_projects p ON p.id = s.project_id
         WHERE c.source_id IN ({placeholders})
           AND c.chunk_text IS NOT NULL
           AND length(c.chunk_text) > 50
         ORDER BY c.source_id, c.chunk_index
         LIMIT 60
        """
        cursor = conn.execute(sql, tuple(source_ids))
        cols = [d[0] for d in cursor.description] if cursor.description else []
        for row in cursor.fetchall():
            d = _row_to_dict(row, cols)
            # chunk_text might be stored as BLOB in some schemas; coerce to str
            txt = d.get("chunk_text")
            if isinstance(txt, (bytes, bytearray)):
                try:
                    d["chunk_text"] = txt.decode("utf-8", errors="ignore")
                except Exception:
                    d["chunk_text"] = str(txt)
            chunks.append(d)
    return chunks


def _build_evidence_block(chunks: List[Dict[str, Any]]) -> str:
    parts = ["--- EVIDENCE ---"]
    for i, c in enumerate(chunks, 1):
        fname = c.get("filename") or f"source_{c.get('source_id')}"
        page = c.get("page_number")
        page_str = f", p.{page}" if page else ""
        text = (c.get("chunk_text") or "").strip()
        # Trim very long chunks to keep prompt manageable
        if len(text) > 1800:
            text = text[:1800] + "..."
        parts.append(f"[{i}] {fname}{page_str}:\n{text}\n")
    return "\n".join(parts)


def _consolidate_citations(answer: str, chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Find [N] references in answer and build citation list, deduped by chunk.

    Re-numbers citations sequentially in order of appearance for cleaner UX.
    """
    pattern = re.compile(r"\[(\d+)\]")
    matches = list(pattern.finditer(answer))

    # Map original chunk index (1-based) -> new ref_id (1-based, in order of appearance)
    order: List[int] = []
    seen = set()
    for m in matches:
        idx = int(m.group(1))
        if 1 <= idx <= len(chunks) and idx not in seen:
            seen.add(idx)
            order.append(idx)

    remap = {old: new for new, old in enumerate(order, 1)}

    # Replace inline citations in reverse so spans don't shift
    new_answer = answer
    for m in sorted(matches, key=lambda x: x.start(), reverse=True):
        idx = int(m.group(1))
        if idx in remap:
            replacement = f"[{remap[idx]}]"
        else:
            replacement = ""
        new_answer = new_answer[: m.start()] + replacement + new_answer[m.end():]

    citations: List[Dict[str, Any]] = []
    for old_idx in order:
        c = chunks[old_idx - 1]
        citations.append({
            "ref_id": remap[old_idx],
            "source_id": c.get("source_id"),
            "filename": c.get("filename") or f"source_{c.get('source_id')}",
            "chunk_id": c.get("chunk_id"),
            "chunk_index": c.get("chunk_index"),
            "page_number": c.get("page_number"),
            "chunk_text": (c.get("chunk_text") or "").strip(),
            "project_name": c.get("project_name"),
        })

    return {"answer": new_answer, "citations": citations}


@router.get("/sessions")
async def list_sessions(project_id: int, user_id: int = 1):
    try:
        with db_manager.get_connection(user_id=user_id) as conn:
            try:
                sessions = conn.execute(
                    "SELECT * FROM core_chat_sessions WHERE project_id = ? ORDER BY created_at DESC",
                    (project_id,),
                ).fetchall()
                return {"status": "success", "data": [dict(s) if hasattr(s, 'keys') else s for s in sessions]}
            except Exception:
                # Table may not exist yet
                return {"status": "success", "data": []}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/query", response_model=ChatResponse)
async def chat_query(req: ChatQuery):
    """RAG chat endpoint.

    1. Fetch chunks for all `source_ids` (across multiple projects).
    2. Build evidence prompt with [N] markers.
    3. Ask AI to answer with inline citations.
    4. Re-index citations and return enriched citation list with chunk_text/filename/page.
    """
    try:
        source_ids = req.source_ids or []
        logger.info(f"🔍 [CHAT] Received request: query={req.query}, source_ids={source_ids}, user_id={req.user_id}")
        if not source_ids:
            raise HTTPException(
                status_code=400,
                detail="กรุณาเลือกไฟล์อย่างน้อย 1 ไฟล์ก่อนส่งข้อความ",
            )

        chunks = _fetch_chunks_for_sources(source_ids)
        logger.info(f"🔍 [CHAT] Fetched {len(chunks)} chunks for {len(source_ids)} sources")

        if not chunks:
            return ChatResponse(
                answer="ไม่พบข้อมูล (chunks) สำหรับไฟล์ที่เลือก กรุณาตรวจสอบว่าไฟล์ถูกประมวลผลสำเร็จแล้ว",
                citations=[],
                session_id=req.session_id,
            )

        evidence = _build_evidence_block(chunks)
        user_content = f"คำถามผู้ใช้: {req.query}\n\n{evidence}"

        ai = get_ai_service()
        answer_text, usage = await ai.process_with_prompt(
            system_prompt=SYSTEM_PROMPT,
            user_content=user_content,
            is_json=False,
        )

        if not answer_text:
            answer_text = "ขออภัย ระบบไม่สามารถสร้างคำตอบได้ในขณะนี้ กรุณาลองใหม่อีกครั้ง"

        result = _consolidate_citations(answer_text, chunks)

        logger.info(
            f"✅ [CHAT] Answer length={len(result['answer'])} citations={len(result['citations'])} usage={usage}"
        )

        return ChatResponse(
            answer=result["answer"],
            citations=result["citations"],
            session_id=req.session_id,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Chat error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

