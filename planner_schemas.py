from pydantic import BaseModel, Field
from typing import List, Dict

class PlanStep(BaseModel):
    id: str
    tool: str
    args: Dict
    save_as: str
    depends_on: List[str] = Field(default_factory=list)

class Plan(BaseModel):
    reasoning_depth: str
    steps: List[PlanStep]
    final_instruction: str
