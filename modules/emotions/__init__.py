"""
Módulo de Análisis de Emociones
"""

from .emotion_analyzer import (
    analyze_emotions,
    analyze_emotions_batch,
    get_emotion_recommendation_rules,
    get_user_emotional_state
)

__all__ = [
    'analyze_emotions',
    'analyze_emotions_batch',
    'get_emotion_recommendation_rules',
    'get_user_emotional_state'
]


