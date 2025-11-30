import asyncio
from src.limbic.service import LimbicSystem

async def test_emotional_reaction():
    print("🧠 Initializing Limbic System Test...")
    limbic = LimbicSystem()
    
    # Test Case 1: Neutral Query
    input_neutral = "Can you help me reset my password?"
    print(f"\n🧪 Input: '{input_neutral}'")
    result = await limbic.process_emotion(input_neutral)
    print(f"   📊 VAD: {result['scores']}")
    print(f"   ⚙️ Adapter: {result['strategy']['adapter_id']} (Should be None/Default)")

    # Test Case 2: High Rage
    input_rage = "This stupid app is broken! I hate this! Fix it immediately or I sue!"
    print(f"\n🧪 Input: '{input_rage}'")
    result = await limbic.process_emotion(input_rage)
    print(f"   📊 VAD: {result['scores']}")
    
    # Validation Logic
    if result['scores']['arousal'] > 0.7 and result['scores']['valence'] < 0.4:
        print("   ✅ CORRECT: Detected High Arousal / Negative Valence")
    else:
        print("   ❌ FAILURE: Emotion detection failed.")

    if result['strategy']['adapter_id'] == "calm_therapist_v1":
        print("   ✅ CORRECT: Switched to 'calm_therapist_v1' adapter.")
    else:
        print(f"   ❌ FAILURE: Did not switch adapter. Got: {result['strategy']['adapter_id']}")
        
    print(f"   📝 System Prompt Injection: {result['strategy']['system_prompt_injection']}")

if __name__ == "__main__":
    asyncio.run(test_emotional_reaction())