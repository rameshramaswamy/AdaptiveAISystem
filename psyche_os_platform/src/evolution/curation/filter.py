from ...immune.pii_engine import PIIEngine

class DeepCleaner:
    def __init__(self):
        # We reuse the engine, but in a real enterprise setting,
        # this would use a larger "transformer" model config for Presidio
        # which is too slow for realtime but perfect for offline.
        self.pii_engine = PIIEngine() 

    def is_safe_for_training(self, text: str) -> bool:
        """
        Returns False if ANY PII is detected.
        We do not redact; we discard. Training on redacted text confuses models.
        """
        # Strict mode: If Presidio finds anything, drop the row.
        sanitized = self.pii_engine.sanitize(text)
        if "<REDACTED>" in sanitized or "<EMAIL>" in sanitized:
            return False
        return True