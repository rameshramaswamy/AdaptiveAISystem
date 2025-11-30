from pydantic import BaseModel
from typing import Dict, Optional, Any

class TaskEvent(BaseModel):
    task_id: str
    user_id: str
    task_type: str # e.g., "analyze_doc", "generate_report"
    payload: Dict[str, Any]
    status: str = "pending"