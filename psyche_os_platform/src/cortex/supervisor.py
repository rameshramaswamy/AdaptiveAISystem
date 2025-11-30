import json
import re
from langchain_core.messages import SystemMessage, HumanMessage
from ..inference.client import InferenceClient # Reuse Phase 1 Client
from .state import AgentState, RoutingDecision

class SupervisorAgent:
    def __init__(self):
        # We need a client that can return JSON for decision making
        # In a real impl, we'd use a specific "Router" adapter here
        self.client = InferenceClient(settings.INFERENCE_URL)
        self.patterns = [
            (re.compile(r"\b(upload|analyze|scan|read)\b.*\b(pdf|file|doc)\b", re.I), "heavy_task"),
            (re.compile(r"\b(search|lookup|find|query)\b", re.I), "tool_use"),
            (re.compile(r"\b(hi|hello|thanks|bye|help)\b", re.I), "respond")
        ]
    async def decide_route(self, state: dict) -> dict:
        last_msg = state["messages"][-1].content
        
        # 1. FAST PATH: Check Regex First
        for pattern, route in self.patterns:
            if pattern.search(last_msg):
                # Construct payload based on route type
                payload = {}
                if route == "heavy_task":
                    # Extract hypothetical filename from text or state
                    payload = {"filename": "detected_doc.pdf"} 
                
                print(f"⚡ Fast-Path Route: {route}")
                return {"next_step": route, "task_payload": payload}

        # 2. SLOW PATH: Real LLM Inference
        # We use Few-Shot Prompting to force strict JSON compliance.
        system_instruction = (
            "You are a routing logic engine. You analyze user input and output JSON.\n"
            "Possible routes:\n"
            "1. 'respond': General chat, greetings, questions.\n"
            "2. 'heavy_task': Requests to process files, analyze documents, or long audits.\n"
            "3. 'tool_use': Explicit requests to search database or lookup info.\n\n"
            "Output Format: {\"next_step\": \"<route>\", \"task_payload\": {<args>}}"
        )

        prompt = (
            f"<s>[INST] {system_instruction}\n\n"
            "User: Hello there!\n"
            "Output: {\"next_step\": \"respond\", \"task_payload\": {}}\n\n"
            "User: Analyze this Q3 financial report PDF.\n"
            "Output: {\"next_step\": \"heavy_task\", \"task_payload\": {\"file_type\": \"pdf\"}}\n\n"
            f"User: {last_msg}\n"
            "Output: [/INST]"
        )

        try:
            # Call the upgraded client
            generated_text = await self.client.generate_text(
                prompt, 
                parameters={"max_new_tokens": 64, "temperature": 0.01} # Near zero temp for logic
            )
            
            # 3. Output Parsing & Validation
            cleaned_json = self._extract_json(generated_text)
            decision = json.loads(cleaned_json)
            
            # Default fallback if keys missing
            if "next_step" not in decision:
                decision["next_step"] = "respond"
            
            print(f"🧠 Supervisor Decision: {decision['next_step']}")
            return decision

        except json.JSONDecodeError:
            print(f"⚠️ Supervisor JSON Fail. Raw: {generated_text}")
            return {"next_step": "respond", "task_payload": {}} # Fail safe to chat
        except Exception as e:
            print(f"⚠️ Supervisor Error: {e}")
            return {"next_step": "respond", "task_payload": {}}
        
    def _extract_json(self, text: str) -> str:
        """
        Helper to find the first valid JSON object in a messy string.
        """
        match = self.json_pattern.search(text)
        if match:
            return match.group(0)
        return "{}"