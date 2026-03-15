# backend/core/domain/sro.py

from dataclasses import dataclass, field
from typing import Dict, Any, Optional
from datetime import datetime

@dataclass(frozen=True)  # frozen=True เพื่อให้ข้อมูล Immutable ป้องกันการแอบแก้ไขค่าระหว่างทาง
class SRODomain:
    """
    [Core Domain Object] 
    นิยามความจริงชุดเดียวของ Knowledge Triplet (SRO) 
    ตามข้อกำหนดใน Blueprint v.2
    """
    subject: str
    relation: str
    object: str
    
    # ข้อมูลเสริมเฉพาะทาง (เช่น relation_type, confidence, raw_snippet)
    # เก็บในรูปแบบ Dictionary เพื่อให้ Plugin ต่างๆ (Research/KRU) ขยายข้อมูลได้เอง
    attributes: Dict[str, Any] = field(default_factory=dict)
    
    # Metadata พื้นฐาน
    status: str = "pending"  # pending, verified, rejected
    source_id: Optional[int] = None
    batch_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        """แปลงเป็น Dictionary สำหรับการบันทึกลงฐานข้อมูลหรือส่งออก JSON"""
        return {
            "subject": self.subject,
            "relation": self.relation,
            "object": self.object,
            "attributes": self.attributes,
            "status": self.status,
            "source_id": self.source_id,
            "batch_id": self.batch_id,
            "created_at": self.created_at.isoformat()
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]):
        """สร้าง Object จาก Dictionary (เช่น ข้อมูลที่ดึงมาจาก DB)"""
        return cls(
            subject=data["subject"],
            relation=data["relation"],
            object=data["object"],
            attributes=data.get("attributes", {}),
            status=data.get("status", "pending"),
            source_id=data.get("source_id"),
            batch_id=data.get("batch_id")
        )

    @property
    def identity(self) -> str:
        """สร้าง Identity เฉพาะตัวเพื่อใช้เช็คความซ้ำซ้อนเบื้องต้น"""
        return f"{self.subject.lower()}|{self.relation.lower()}|{self.object.lower()}"