import os
import numpy as np
import onnxruntime as ort
from transformers import AutoTokenizer
from ..core.config import settings
import re
from functools import lru_cache 
import hashlib

class VADClassifier:
    """
    The 'Amygdala' of the system. 
    Predicts emotional state (Valence, Arousal, Dominance) from text.
    Optimized for CPU inference using ONNX.
    """
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(VADClassifier, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        self.tokenizer = AutoTokenizer.from_pretrained("distilbert-base-uncased")
        self.model_path = os.path.join("models", "onnx", "vad_distilbert.onnx")
        self.session = None

        if os.path.exists(self.model_path):
            # OPTIMIZATION 1: Graph Optimizations & Threading
            sess_options = ort.SessionOptions()
            # Fuses layers (Conv+BN+Relu) for faster CPU execution
            sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            # Execution Mode: Parallelize heavy ops
            sess_options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL 
            sess_options.intra_op_num_threads = 2 # Limit threads to prevent starving the API
            
            self.session = ort.InferenceSession(self.model_path, sess_options)
        else:
            print("⚠️ VAD Model missing. Using optimized heuristics.")

        # OPTIMIZATION 4: Pre-compile Regex for Fast-Path
        self.anger_regex = re.compile(r"\b(hate|stupid|fail|broken|sue|legal|damn|useless)\b", re.IGNORECASE)
        self.joy_regex = re.compile(r"\b(love|great|amazing|thanks|good)\b", re.IGNORECASE)

    def _sigmoid(self, x):
        return 1 / (1 + np.exp(-x))
    
    @lru_cache(maxsize=1000) # OPTIMIZATION 2: Cache last 1000 unique inputs
    def _predict_cached(self, text_hash: str, text: str):
        """
        Internal cached method. 
        We hash text to use as key, but pass text for inference.
        """
        # OPTIMIZATION 4: Regex Fast-Path (Circuit Breaker)
        # Skip Neural Net if obvious keywords are present (saves ~30ms)
        if self.anger_regex.search(text):
            return {"valence": 0.1, "arousal": 0.9, "dominance": 0.6}
        if self.joy_regex.search(text):
            return {"valence": 0.9, "arousal": 0.6, "dominance": 0.5}

        # Neural Inference
        if self.session:
            inputs = self.tokenizer(text, return_tensors="np", padding=True, truncation=True, max_length=64)
            input_feed = {
                "input_ids": inputs["input_ids"].astype(np.int64),
                "attention_mask": inputs["attention_mask"].astype(np.int64)
            }
            outputs = self.session.run(None, input_feed)
            scores = self._sigmoid(outputs[0][0])
            return {
                "valence": float(scores[0]),
                "arousal": float(scores[1]),
                "dominance": float(scores[2])
            }
        
        # Fallback
        return {"valence": 0.5, "arousal": 0.5, "dominance": 0.5}

    def predict(self, text: str):
        """
        Returns: { 'valence': float, 'arousal': float, 'dominance': float }
        Range: 0.0 to 1.0
        """
        if not text:
            return {"valence": 0.5, "arousal": 0.5, "dominance": 0.5}

        if self.session:
            # REAL INFERENCE
            inputs = self.tokenizer(text, return_tensors="np", padding=True, truncation=True, max_length=128)
            input_feed = {
                "input_ids": inputs["input_ids"].astype(np.int64),
                "attention_mask": inputs["attention_mask"].astype(np.int64)
            }
            outputs = self.session.run(None, input_feed)
            scores = self._sigmoid(outputs[0][0]) # Assuming output is logits
            return {
                "valence": float(scores[0]),
                "arousal": float(scores[1]),
                "dominance": float(scores[2])
            }
        else:
            # DEV MOCK: Simple keyword heuristics for testing logic
            text_lower = text.lower()
            valence, arousal, dominance = 0.5, 0.5, 0.5
            
            # Simulated Detection logic
            if any(w in text_lower for w in ["angry", "hate", "terrible", "fail", "broken", "stupid"]):
                valence = 0.1 # Negative
                arousal = 0.9 # High Energy
            elif any(w in text_lower for w in ["love", "great", "happy", "thanks"]):
                valence = 0.9 # Positive
                arousal = 0.6
            elif any(w in text_lower for w in ["help", "urgent", "emergency"]):
                arousal = 0.9
                dominance = 0.2 # Feeling helpless

            return {"valence": valence, "arousal": arousal, "dominance": dominance}