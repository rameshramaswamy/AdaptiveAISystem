import requests
import json
import time

BASE_URL = "http://localhost:8000/api/v1/chat/stream"
USER_ID = "test_user_007"

def send_message(message):
    payload = {"message": message, "user_id": USER_ID}
    print(f"\n🔵 USER: {message}")
    print("🟢 AI: ", end="")
    
    full_response = ""
    with requests.post(BASE_URL, json=payload, stream=True) as r:
        for line in r.iter_lines():
            if line:
                decoded = line.decode('utf-8')
                if decoded.startswith("data:"):
                    token_json = decoded.replace("data: ", "")
                    if token_json == "[DONE]": break
                    try:
                        # Handle the orjson bytes/string format
                        data = json.loads(token_json)
                        token = data.get("token", "")
                        print(token, end="", flush=True)
                        full_response += token
                    except:
                        pass
    print("\n")
    return full_response

def test_memory_flow():
    # Turn 1: Establish Context
    send_message("Hi, my name is Alex and I am a Python Developer.")
    
    # Simulate time passing / New Request
    print("... (Simulating 5 minutes later) ...")
    time.sleep(1)
    
    # Turn 2: Test Recall (RAG + History)
    response = send_message("What is my name and what do I do?")
    
    if "Alex" in response and "Python" in response:
        print("✅ SUCCESS: Memory Recall verified.")
    else:
        print("❌ FAILURE: Model is amnesiac.")

if __name__ == "__main__":
    test_memory_flow()