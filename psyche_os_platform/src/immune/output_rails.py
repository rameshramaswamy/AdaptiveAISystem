from .input_rails import SemanticShield # Reuse the singleton

class OutputRails:
    def __init__(self):
        self.semantic_shield = SemanticShield()
        
        # Basic keyword blocklist for immediate "bad word" stopping
        # This is faster than vectors for simple profanity
        self.blocklist = {"badword1", "badword2"} # Replace with real list

    def validate(self, text: str):
        """
        Scans AI output for toxicity.
        """
        if not text:
            return text

        # 1. Fast Keyword Check
        text_lower = text.lower()
        if any(word in text_lower for word in self.blocklist):
             raise ToxicityException("Profanity detected in output.")

        # 2. Semantic Vector Check
        # Prevents "polite" hate speech or dangerous instructions
        result = self.semantic_shield.check_safety(text)
        if not result["safe"]:
             # If the AI generated something toxic, we must block it entirely
             raise ToxicityException(f"AI Safety Triggered: {result['reason']}")
        
        return True

class ToxicityException(Exception):
    pass