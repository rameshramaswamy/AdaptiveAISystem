import asyncio
import os
import json
from src.evolution.service import EvolutionaryEngine
from src.evolution.ingestion.storage import DataLake

async def test_full_cycle():
    # 1. Seed Fake Data
    lake = DataLake()
    sample_logs = [
        {
            "user_input": "How do I reset my password?",
            "ai_response": "Go to settings and click reset.",
            "persona": "support",
            "vad_scores": {"valence": 0.5, "arousal": 0.2}
        },
        {
            "user_input": "You are useless!",
            "ai_response": "I apologize. How can I improve?",
            "persona": "support",
            "vad_scores": {"valence": 0.1, "arousal": 0.9}
        },
        {
            "user_input": "Write a python script for S3 upload.",
            "ai_response": "import boto3\ns3 = boto3.client('s3')...", # Good answer
            "persona": "coding_mentor",
            "vad_scores": {"valence": 0.6, "arousal": 0.5}
        }
    ]
    
    # Write to today's log file manually to simulate ingestion
    for log in sample_logs:
        await lake.save_interaction(log)

    print("🌱 Seeded Data Lake with 3 mock interactions.")

    # 2. Run Engine
    engine = EvolutionaryEngine()
    
    # We mock the Inference Client inside the Judge to avoid needing a real LLM for this test
    # Monkey-patching for test
    async def mock_grade(*args, **kwargs):
        # Simulate: Short answers get low score, Code gets high score
        prompt = args[0]
        if "boto3" in prompt:
            return '{"score": 5, "reason": "Good code."}'
        return '{"score": 3, "reason": "Average."}'
    
    engine.judge.client.generate_text = mock_grade

    await engine.run_daily_cycle()

if __name__ == "__main__":
    asyncio.run(test_full_cycle())