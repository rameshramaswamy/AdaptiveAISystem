import asyncio
from src.cortex.graph import CortexGraph
from src.workers.task_processor import main as worker_main

async def test_supervisor_flow():
    cortex = CortexGraph()
    user_id = "enterprise_user_99"

    # Scenario 1: Simple Chat
    print("\n🧪 Test 1: Simple Chat")
    res1 = await cortex.run("Hello, how are you?", user_id)
    print(f"   Step: {res1['next_step']} (Expected: respond)")

    # Scenario 2: Heavy Task
    print("\n🧪 Test 2: Heavy PDF Analysis")
    # Note: We need RabbitMQ running for this to actually publish
    try:
        res2 = await cortex.run("Please analyze this PDF report for me.", user_id)
        print(f"   Step: {res2['next_step']} (Expected: heavy_task)")
        print(f"   Response: {res2['messages'][-1].content}")
    except Exception as e:
        print(f"   ⚠️ RabbitMQ not reachable? Error: {e}")
        print("   (Ensure docker-compose is up)")

if __name__ == "__main__":
    asyncio.run(test_supervisor_flow())