# utils/evaluator.py
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import logging
import config

logger = logging.getLogger(__name__)

class AnswerEvaluator:
    def __init__(self):
        self.model = None
        self.load_model()
    
    def load_model(self):
        """Load sentence transformer model"""
        try:
            logger.info(f"Loading embeddings model: {config.EMBEDDINGS_MODEL_NAME}")
            self.model = SentenceTransformer(config.EMBEDDINGS_MODEL_NAME)
            logger.info("Embeddings model loaded successfully")
        except Exception as e:
            logger.error(f"Error loading embeddings model: {e}")
            raise
    
    def evaluate_answer(self, user_answer, ideal_answer):
        """
        Evaluate user's answer against ideal answer
        Returns score (0-100), similarity metrics, and optional feedback list
        """
        try:
            # Normalize inputs
            user_answer = (user_answer or "").strip()
            ideal_answer = (ideal_answer or "").strip() or "."

            # Completely empty answer -> distinct response + guidance
            if len(user_answer) == 0:
                return {
                    'score': 0.0,
                    'similarity': 0.0,
                    'length_ratio': 0.0,
                    'metrics': {
                        'semantic_similarity': 0.0,
                        'length_penalty': 0.0,
                        'completeness': 0.0
                    },
                    'feedback': [
                        "Please provide an answer — even a brief approach helps the interviewer understand your thinking.",
                        "If unsure, describe how you would approach the problem step-by-step.",
                        "Try to speak for at least 20–30 seconds to give a complete response."
                    ]
                }

            # Short-answer policy (len < 15 words) -> forgiving score + actionable tips
            words = [w for w in user_answer.split() if w]
            if len(words) < 15:
                length_ratio = len(words) / max(len(ideal_answer.split()), 1)
                completeness = float(min(len(words) / 30, 1.0))
                return {
                    'score': 35.0,
                    'similarity': 0.0,
                    'length_ratio': float(length_ratio),
                    'metrics': {
                        'semantic_similarity': 0.0,
                        'length_penalty': 0.0,
                        'completeness': completeness
                    },
                    'feedback': [
                        "Try to provide at least one meaningful point or example in your answer.",
                        "Even if unsure, explain how you would approach solving the problem (steps, tradeoffs).",
                        "Short answers affect scoring — aim for ~20–30 seconds of clear speech."
                    ]
                }

            # Generate embeddings (actual scoring path)
            user_embedding = self.model.encode([user_answer])[0]
            ideal_embedding = self.model.encode([ideal_answer])[0]
            
            # Calculate cosine similarity (range -1..1)
            similarity = cosine_similarity(
                user_embedding.reshape(1, -1),
                ideal_embedding.reshape(1, -1)
            )[0][0]

            # Friendly scaling: map cosine (-1..1) -> 0..100 but be forgiving for low raw cosine
            raw_score = (similarity + 1.0) * 50.0  # maps -1->0, 0->50, 1->100
            # Make scoring forgiving: lift very low scores a bit so normal answers don't get extreme lows
            if raw_score < 40.0:
                raw_score = raw_score + 20.0

            # Length heuristics
            length_ratio = len(words) / max(len(ideal_answer.split()), 1)
            length_score = self._calculate_length_score(length_ratio)

            # Completeness (simple heuristic)
            completeness = min(len(words) / 30.0, 1.0)

            # Combine with weights (semantic still primary but softened)
            combined = (
                raw_score * 0.70 +      # semantic (already in 0..100)
                (length_score * 100.0) * 0.15 +  # length_score is 0..1 -> scale to 0..100
                (completeness * 100.0) * 0.15
            )

            score = max(0.0, min(100.0, combined))
            
            return {
                'score': round(score, 2),
                'similarity': float(similarity),
                'length_ratio': float(length_ratio),
                'metrics': {
                    'semantic_similarity': float(similarity),
                    'length_penalty': float(length_score),
                    'completeness': float(completeness)
                }
            }
            
        except Exception as e:
            logger.error(f"Error evaluating answer: {e}", exc_info=True)
            # Fallback scoring
            return {
                'score': 50.0,
                'similarity': 0.5,
                'length_ratio': 1.0,
                'metrics': {
                    'semantic_similarity': 0.5,
                    'length_penalty': 0.5,
                    'completeness': 0.5
                }
            }
    
    def _calculate_length_score(self, ratio):
        """Calculate score based on answer length ratio"""
        # Optimal ratio is 0.8 to 1.5 (80% to 150% of ideal length)
        if 0.8 <= ratio <= 1.5:
            return 1.0
        elif ratio < 0.8:
            return ratio / 0.8  # Penalize short answers (soft)
        else:
            return max(0.5, 1.5 / ratio)  # Penalize very long answers

# Global instance
evaluator = AnswerEvaluator()
