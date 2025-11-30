import requests
import json
import sys

def test_stream():
    url = "http://localhost:8000/api/v1/chat/stream"
    payload = {
        "message": "Hello, system. Are you online?",
        "user_id": "tester_01"
    }

    print(f"📡 Connecting to {url}...")
    
    try:
        with requests.post(url, json=payload, stream=True) as r:
            if r.status_code != 200:
                print(f"Error: {r.status_code} - {r.text}")
                return

            print("🟢 Stream started:\n")
            print("-" * 50)
            
            for line in r.iter_lines():
                if line:
                    decoded_line = line.decode('utf-8')
                    if decoded_line.startswith("data:"):
                        data = decoded_line.replace("data: ", "")
                        if data == "[DONE]":
                            break
                        # Print without newline to reconstruct the sentence
                        sys.stdout.write(data)
                        sys.stdout.flush()
            
            print("\n" + "-" * 50)
            print("\n✅ Stream complete.")

    except requests.exceptions.ConnectionError:
        print("❌ Could not connect. Is the server running?")

if __name__ == "__main__":
    test_stream()