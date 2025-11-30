from langgraph.graph import StateGraph, END
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver 
from sqlalchemy.ext.asyncio import create_async_engine
from ..core.config import settings
from .state import AgentState
class CortexGraph:
    def __init__(self):
        self.supervisor = SupervisorAgent()
        self.workflow = StateGraph(AgentState)
        
        # Add Nodes
        self.workflow.add_node("supervisor", self.supervisor.decide_route)
        self.workflow.add_node("task_dispatcher", self.dispatch_task)
        
        # Add Edges
        self.workflow.set_entry_point("supervisor")
        
        self.workflow.add_conditional_edges(
            "supervisor",
            lambda x: x["next_step"],
            {
                "respond": END,          # Return control to normal Orchestrator
                "tool_use": END,         # (Future Phase)
                "heavy_task": "task_dispatcher"
            }
        )
        
        self.workflow.add_edge("task_dispatcher", END)
 

    @classmethod
    async def get_checkpointer(cls):
        """
        Singleton Connection Pool for Graph State
        """
        if cls._checkpointer is None:
            # Create engine specifically for checkpointer
            engine = create_async_engine(settings.DATABASE_URL, pool_size=5)
            cls._checkpointer = AsyncPostgresSaver(engine)
            # Ensure tables exist (Run this once or in migration script)
            await cls._checkpointer.setup() 
        return cls._checkpointer


    async def dispatch_task(self, state: AgentState):
        """
        Node that pushes job to RabbitMQ.
        """
        event = TaskEvent(
            task_id=str(uuid.uuid4()),
            user_id=state["user_id"],
            task_type="analyze_doc",
            payload=state["task_payload"]
        )
        await TaskPublisher.publish_task(event)
        
        # Return a message to the user immediately
        return {
            "messages": [
                SystemMessage(content="I have queued your document for deep analysis. You will be notified when complete.")
            ]
        }


    
    async def run(self, user_input: str, user_id: str, thread_id: str = None):
        # OPTIMIZATION: Persistence
        checkpointer = await self.get_checkpointer()
        
        # Compile with checkpointer
        app = self.workflow.compile(checkpointer=checkpointer)
        
        # Use thread_id to resume previous state
        config = {"configurable": {"thread_id": thread_id or user_id}}
        
        inputs = {
            "messages": [HumanMessage(content=user_input)], 
            "user_id": user_id,
        }
        
        return await app.ainvoke(inputs, config=config)