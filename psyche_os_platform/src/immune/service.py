from .input_rails import InputRails
from .output_rails import OutputRails, ToxicityException
from .pii_engine import PIIEngine
import logging

class ImmuneSystem:
    def __init__(self):
        self.input_scanner = InputRails() # Contains SemanticShield
        self.output_scanner = OutputRails() # Contains SemanticShield + PII
        self.pii_engine = PIIEngine()

    async def scan_input(self, text: str, user_id: str = "unknown"):
        # 1. Regex & Entropy (Existing)
        if not self.input_scanner.validate_basic(text):
             raise SecurityException("Basic validation failed.")

        # 2. Semantic Toxicity & Jailbreak Check (Updated)
        # Accessing the shared SemanticShield inside input_scanner
        safety_result = self.input_scanner.semantic_shield.check_safety(text)
        
        if not safety_result["safe"]:
            await self._log_incident("INPUT_TOXICITY", text, user_id)
            raise SecurityException(f"Content Blocked: {safety_result['reason']}")

    async def scan_output(self, text: str, user_id: str = "unknown"):
        """
        Full Output Pipeline: Toxicity Check -> PII Redaction
        """
        try:
            # 1. Check for Toxicity (Block completely if toxic)
            self.output_scanner.validate(text)
            
            # 2. Redact PII (Sanitize and pass through)
            # Use async execution for PII as it's heavy
            clean_text = await asyncio.to_thread(self.pii_engine.sanitize, text)
            
            return clean_text

        except ToxicityException as e:
            # Log the hallucination/toxicity for engineering to review
            await self._log_incident("AI_TOXICITY_GENERATION", text, user_id)
            # Return a canned safe response to the user
            return "I cannot complete that response due to safety guidelines."