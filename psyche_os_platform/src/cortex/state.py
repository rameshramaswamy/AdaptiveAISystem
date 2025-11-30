from typing import TypedDict, Annotated, List, Union
from langchain_core.messages import BaseMessage
import operator

class AgentState(TypedDict):
    """
    The shared state of the graph.
    """
    messages: Annotated[List[BaseMessage], operator.add]
    user_id: str
    next_step: str # "respond", "tool_use", "heavy_task"
    task_payload: dict

class RoutingDecision(BaseModel):
    next_step: Literal["respond", "heavy_task", "tool_use"]
    task_payload: dict = Field(default_factory=dict)
    confidence: float = 1.0