from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig

class PIIEngine:
    """
    Wraps Microsoft Presidio to detect and anonymize sensitive data.
    """
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(PIIEngine, cls).__new__(cls)
            cls._instance.analyzer = AnalyzerEngine()
            cls._instance.anonymizer = AnonymizerEngine()
        return cls._instance

    def sanitize(self, text: str) -> str:
        """
        Scans text for PII and replaces it with <REDACTED_TYPE>.
        """
        if not text:
            return ""

        # 1. Analyze: Find PII entities
        results = self.analyzer.analyze(
            text=text,
            entities=["PHONE_NUMBER", "EMAIL_ADDRESS", "CREDIT_CARD", "US_SSN"],
            language='en'
        )

        # 2. Anonymize: Replace found entities
        anonymized_result = self.anonymizer.anonymize(
            text=text,
            analyzer_results=results,
            operators={
                "DEFAULT": OperatorConfig("replace", {"new_value": "<REDACTED>"}),
                "PHONE_NUMBER": OperatorConfig("replace", {"new_value": "<PHONE>"}),
                "EMAIL_ADDRESS": OperatorConfig("replace", {"new_value": "<EMAIL>"})
            }
        )

        return anonymized_result.text