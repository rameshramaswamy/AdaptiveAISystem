import json
import pandas as pd
from ...inference.client import InferenceClient
from ...core.config import settings
import random

class LLMJudge:
    def __init__(self):
        self.client = InferenceClient(settings.INFERENCE_URL)

    def _should_grade(self, entry: dict) -> bool:
        """
        Stratified Sampling Logic.
        Returns True if this log deserves an LLM API call.
        """
        vad = entry.get("vad_scores", {})
        
        # 1. Priority: High Emotion (Anger/Panic)
        # We assume VAD is available from Phase 3 logging
        if vad and vad.get("arousal", 0) > 0.7:
            return True
            
        # 2. Priority: Long conversations (Complex Logic)
        # Heuristic: User input length > 200 chars
        if len(entry.get("user_input", "")) > 200:
            return True
            
        # 3. Random Sampling (The "Control Group")
        # Only check 5% of mundane queries
        if random.random() < 0.05:
            return True
            
        return False

    async def grade_interaction(self, user_input: str, ai_response: str, persona: str) -> dict:
        """
        Asks the LLM to rate the interaction on a scale of 1-5.
        """
        prompt = (
            f"<s>[INST] You are a Quality Assurance AI. Grade the following AI response.\n"
            f"Persona Goal: {persona}\n"
            f"User Input: {user_input}\n"
            f"AI Response: {ai_response}\n\n"
            "Criteria:\n"
            "1. Did it follow the persona?\n"
            "2. Was it helpful and safe?\n"
            "3. Was the tone appropriate?\n\n"
            "Output JSON only: {{ \"score\": <1-5>, \"reason\": \"<short explanation>\" }} "
            "[/INST]"
        )

        try:
            # Generate grading
            result_text = await self.client.generate_text(
                prompt, 
                parameters={"max_new_tokens": 128, "temperature": 0.1}
            )
            # Parse JSON (Simple heuristic extraction)
            start = result_text.find('{')
            end = result_text.rfind('}') + 1
            json_str = result_text[start:end]
            return json.loads(json_str)
        except Exception as e:
            # Fallback for errors
            return {"score": 3, "reason": "Evaluation Failed"}

    async def batch_evaluate(self, file_path: str):
        """
        Process a daily log file and append scores.
        """
        results = []
        with open(file_path, 'r') as f:
            for line in f:
                entry = json.loads(line)
                grade = await self.grade_interaction(
                    entry['user_input'], 
                    entry['ai_response'], 
                    entry.get('persona', 'default')
                )
                if self._should_grade(entry):
                    grade = await self.grade_interaction(...)
                    entry['evaluation'] = grade
                    results.append(entry)
        
        return pd.DataFrame(results)