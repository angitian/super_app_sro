# backend/plugins/research/insights_api.py

from fastapi import APIRouter, HTTPException
import logging

logger = logging.getLogger(__name__)

# Create separate router for insights
router = APIRouter(
    prefix="/api/research",
    tags=["Plugin: Research Insights"]
)

@router.get("/insights/{project_id}")
async def get_project_insights(project_id: int):
    """Get project insights with plant growth visualization (Mock Data)"""
    try:
        # Mock data for plant growth visualization (Node/Edge structure)
        mock_insights = {
            "status": "success",
            "project_id": project_id,
            "data": [
                {
                    "id": "seedling",
                    "type": "node",
                    "label": "ต้นกล้า",
                    "description": "เริ่มต้นจากเมล็ดพันธุ์คุณภาพ",
                    "position": {"x": 100, "y": 300},
                    "color": "#10b981",
                    "icon": "seedling",
                    "metrics": {
                        "germination_rate": "95%",
                        "days_to_emerge": 7,
                        "vigor_score": 8.5
                    }
                },
                {
                    "id": "light_connection",
                    "type": "edge",
                    "from": "seedling",
                    "to": "light_phase",
                    "label": "การสังเคราะห์แสง",
                    "description": "แสงแดดช่วยให้เติบโต",
                    "color": "#fbbf24",
                    "width": 3,
                    "metrics": {
                        "light_hours": 12,
                        "intensity": "high",
                        "efficiency": "85%"
                    }
                },
                {
                    "id": "light_phase",
                    "type": "node",
                    "label": "เฟสแสง",
                    "description": "การเจริญเติบโตด้วยแสง",
                    "position": {"x": 300, "y": 200},
                    "color": "#fbbf24",
                    "icon": "sun",
                    "metrics": {
                        "leaf_area": "250 cm²",
                        "chlorophyll": "high",
                        "photosynthesis_rate": "12 μmol/m²/s"
                    }
                },
                {
                    "id": "growth_connection",
                    "type": "edge",
                    "from": "light_phase",
                    "to": "yield",
                    "label": "การเจริญเติบโต",
                    "description": "พัฒนาการสู่การผลิต",
                    "color": "#3b82f6",
                    "width": 4,
                    "metrics": {
                        "growth_rate": "2.5 cm/week",
                        "biomass_increase": "150%",
                        "efficiency": "92%"
                    }
                },
                {
                    "id": "yield",
                    "type": "node",
                    "label": "ผลผลิต",
                    "description": "เก็บเกี่ยวผลผลิต",
                    "position": {"x": 500, "y": 300},
                    "color": "#ef4444",
                    "icon": "harvest",
                    "metrics": {
                        "yield_weight": "2.8 kg/plant",
                        "quality_score": "A+",
                        "market_value": "high"
                    }
                }
            ],
            "summary": {
                "total_nodes": 3,
                "total_edges": 2,
                "growth_efficiency": "92%",
                "project_health": "excellent",
                "estimated_completion": "85%"
            }
        }
        
        return mock_insights
        
    except Exception as e:
        logger.error(f"Error getting insights for project {project_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get insights: {str(e)}")
