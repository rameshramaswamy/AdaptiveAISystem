class EmotionalMapper:
    """
    Decides the Strategy based on Configurable Rules.
    """
    
    def __init__(self):
        # Default Rules (Could be loaded from Redis/JSON)
        self.rules = [
            {
                "name": "Rage_Deescalation",
                "condition": lambda v, a, d: a > 0.8 and v < 0.4,
                "strategy": {
                    "adapter_id": "calm_therapist_v1",
                    "prompt": " [CRITICAL: User is furious. Validate feelings. Be concise.]",
                    "temp": 0.3
                }
            },
            {
                "name": "Depression_Support",
                "condition": lambda v, a, d: v < 0.3 and a < 0.4,
                "strategy": {
                    "adapter_id": "empathetic_support_v1",
                    "prompt": " [User is sad. Be gentle and encouraging.]",
                    "temp": 0.6
                }
            }
        ]

    def update_rules(self, new_rules_json):
        """Allow hot-swapping rules at runtime without restarting pod"""
        # Parsing logic would go here
        pass
    
    @staticmethod
    def get_strategy(self, vad_scores: dict, current_persona_config: dict = None):
        v = vad_scores["valence"]
        a = vad_scores["arousal"]
        d = vad_scores["dominance"]

        # Default Strategy
        strategy = {
            "adapter_id": current_persona_config.get("lora_adapter_id") if current_persona_config else None,
            "system_prompt_injection": "",
            "temperature": 0.7
        }

        # Evaluate Rules in Order
        for rule in self.rules:
            if rule["condition"](v, a, d):
                s = rule["strategy"]
                # Override if rule dictates specific adapter
                if s["adapter_id"]:
                    strategy["adapter_id"] = s["adapter_id"]
                strategy["system_prompt_injection"] = s["prompt"]
                strategy["temperature"] = s["temp"]
                break # First match wins priority

        return strategy