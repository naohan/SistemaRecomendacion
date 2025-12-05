"""
Análisis de Emociones Avanzado
===============================
Detecta emociones específicas en textos: felicidad, estrés, cansancio, sorpresa, decepción.
Basado en diccionarios de palabras clave y patrones lingüísticos.
"""

import re
from typing import Dict, Any, List
from collections import Counter


# Diccionarios de emociones (español e inglés)
EMOTION_WORDS = {
    'happiness': {
        'es': {
            'feliz', 'alegre', 'contento', 'emocionado', 'entusiasmado', 'eufórico',
            'maravillado', 'encantado', 'satisfecho', 'radiante', 'jubiloso',
            'me encantó', 'amé', 'increíble', 'fantástico', 'espectacular',
            'perfecto', 'hermoso', 'divertido', 'genial', 'asombroso'
        },
        'en': {
            'happy', 'joyful', 'excited', 'thrilled', 'euphoric', 'delighted',
            'amazed', 'wonderful', 'fantastic', 'amazing', 'awesome', 'great',
            'loved', 'enjoyed', 'perfect', 'beautiful', 'fun', 'brilliant'
        }
    },
    'stress': {
        'es': {
            'estresado', 'ansioso', 'nervioso', 'preocupado', 'agobiado',
            'presionado', 'tenso', 'inquieto', 'intranquilo', 'desesperado',
            'urgente', 'apresurado', 'corriendo', 'sin tiempo', 'presión',
            'difícil', 'complicado', 'problemático', 'confuso', 'caótico'
        },
        'en': {
            'stressed', 'anxious', 'nervous', 'worried', 'overwhelmed',
            'pressured', 'tense', 'restless', 'desperate', 'urgent',
            'rushed', 'hurried', 'difficult', 'complicated', 'problematic',
            'confusing', 'chaotic', 'pressure', 'strain', 'tension'
        }
    },
    'tiredness': {
        'es': {
            'cansado', 'agotado', 'fatigado', 'exhausto', 'rendido',
            'sin energía', 'débil', 'desgastado', 'quebrado', 'dormido',
            'necesito descansar', 'muy cansado', 'sin fuerzas', 'agotamiento',
            'necesito sentarme', 'descansar', 'reposar', 'relajarme'
        },
        'en': {
            'tired', 'exhausted', 'fatigued', 'worn out', 'drained',
            'weary', 'spent', 'beat', 'sleepy', 'drowsy',
            'need rest', 'very tired', 'no energy', 'exhaustion',
            'need to sit', 'rest', 'relax', 'take a break'
        }
    },
    'surprise': {
        'es': {
            'sorprendido', 'asombrado', 'impresionado', 'impactado', 'maravillado',
            'increíble', 'no puedo creer', 'wow', 'impresionante', 'espectacular',
            'sorprendente', 'inesperado', 'inesperadamente', 'de repente',
            'nunca pensé', 'no esperaba', 'qué sorpresa', 'increíblemente'
        },
        'en': {
            'surprised', 'amazed', 'impressed', 'shocked', 'astonished',
            'incredible', "can't believe", 'wow', 'impressive', 'spectacular',
            'surprising', 'unexpected', 'suddenly', 'never thought',
            "didn't expect", 'what a surprise', 'incredibly'
        }
    },
    'disappointment': {
        'es': {
            'decepcionado', 'desilusionado', 'frustrado', 'descontento',
            'insatisfecho', 'molesto', 'disgustado', 'desagradable',
            'no cumplió expectativas', 'esperaba más', 'no valió la pena',
            'pérdida de tiempo', 'malo', 'terrible', 'horrible', 'pésimo',
            'no recomiendo', 'no volvería', 'desastre', 'fracaso'
        },
        'en': {
            'disappointed', 'disillusioned', 'frustrated', 'discontent',
            'dissatisfied', 'annoyed', 'disgusted', 'unpleasant',
            "didn't meet expectations", 'expected more', "wasn't worth it",
            'waste of time', 'bad', 'terrible', 'horrible', 'awful',
            "don't recommend", "wouldn't go back", 'disaster', 'failure'
        }
    }
}

# Patrones de intensidad
INTENSITY_PATTERNS = {
    'high': {
        'es': {'muy', 'extremadamente', 'súper', 'realmente', 'totalmente', 'completamente'},
        'en': {'very', 'extremely', 'super', 'really', 'totally', 'completely', 'absolutely'}
    },
    'low': {
        'es': {'un poco', 'ligeramente', 'algo', 'bastante'},
        'en': {'a bit', 'slightly', 'somewhat', 'quite', 'rather'}
    }
}


def analyze_emotions(text: str) -> Dict[str, Any]:
    """
    Analiza emociones en un texto.
    
    Args:
        text: Texto a analizar
    
    Returns:
        Diccionario con emociones detectadas y sus scores
    """
    if not text or not isinstance(text, str):
        return {
            'emotions': {},
            'dominant_emotion': None,
            'emotion_scores': {},
            'confidence': 0.0
        }
    
    text_lower = text.lower()
    words = set(re.findall(r'\b\w+\b', text_lower))
    
    emotion_scores = {}
    total_matches = 0
    
    # Detectar cada emoción
    for emotion_name, languages in EMOTION_WORDS.items():
        score = 0.0
        matches = 0
        
        for lang, emotion_words in languages.items():
            # Contar coincidencias
            matches_found = len(words.intersection(emotion_words))
            if matches_found > 0:
                score += matches_found
                matches += matches_found
        
        # Detectar intensidad
        intensity_multiplier = 1.0
        for intensity_level, patterns in INTENSITY_PATTERNS.items():
            for lang, intensity_words in patterns.items():
                if any(word in text_lower for word in intensity_words):
                    if intensity_level == 'high':
                        intensity_multiplier = 1.5
                    elif intensity_level == 'low':
                        intensity_multiplier = 0.7
                    break
        
        # Normalizar por longitud del texto
        total_words = len(text.split())
        if total_words > 0:
            normalized_score = (score * intensity_multiplier) / max(total_words, 1)
        else:
            normalized_score = 0.0
        
        emotion_scores[emotion_name] = round(normalized_score, 3)
        total_matches += matches
    
    # Determinar emoción dominante
    if emotion_scores:
        dominant_emotion = max(emotion_scores.items(), key=lambda x: x[1])
        if dominant_emotion[1] > 0:
            dominant_emotion_name = dominant_emotion[0]
            confidence = min(dominant_emotion[1] * 2, 1.0)  # Normalizar a 0-1
        else:
            dominant_emotion_name = None
            confidence = 0.0
    else:
        dominant_emotion_name = None
        confidence = 0.0
    
    return {
        'emotions': emotion_scores,
        'dominant_emotion': dominant_emotion_name,
        'emotion_scores': emotion_scores,
        'confidence': round(confidence, 3),
        'total_matches': total_matches
    }


def get_emotion_recommendation_rules(emotion: str) -> Dict[str, Any]:
    """
    Obtiene reglas de recomendación basadas en la emoción detectada.
    
    Args:
        emotion: Nombre de la emoción dominante
    
    Returns:
        Diccionario con reglas de recomendación
    """
    rules = {
        'happiness': {
            'preferred_activities': ['trekking', 'hiking', 'adventure', 'outdoor', 'panoramic_views'],
            'avoid_activities': [],
            'activity_level': 'high',
            'duration_preference': 'long',
            'description': 'Usuario está feliz y con energía - recomendar actividades desafiantes'
        },
        'stress': {
            'preferred_activities': ['spa', 'thermal_baths', 'relaxation', 'quiet_places', 'museums'],
            'avoid_activities': ['trekking', 'hiking', 'adventure', 'crowded'],
            'activity_level': 'low',
            'duration_preference': 'short',
            'description': 'Usuario está estresado - recomendar actividades tranquilas y relajantes'
        },
        'tiredness': {
            'preferred_activities': ['museums', 'temples', 'cultural_centers', 'short_walks', 'viewpoints'],
            'avoid_activities': ['trekking', 'hiking', 'long_tours', 'adventure'],
            'activity_level': 'low',
            'duration_preference': 'short',
            'description': 'Usuario está cansado - recomendar actividades cortas y accesibles'
        },
        'surprise': {
            'preferred_activities': ['unique_experiences', 'hidden_gems', 'unusual', 'cultural', 'historical'],
            'avoid_activities': [],
            'activity_level': 'medium',
            'duration_preference': 'medium',
            'description': 'Usuario está sorprendido - recomendar experiencias únicas e inesperadas'
        },
        'disappointment': {
            'preferred_activities': ['highly_rated', 'popular', 'must_see', 'top_attractions'],
            'avoid_activities': ['low_rated', 'controversial'],
            'activity_level': 'medium',
            'duration_preference': 'medium',
            'description': 'Usuario está decepcionado - recomendar solo lugares altamente valorados'
        }
    }
    
    return rules.get(emotion, {
        'preferred_activities': [],
        'avoid_activities': [],
        'activity_level': 'medium',
        'duration_preference': 'medium',
        'description': 'Sin preferencias específicas basadas en emociones'
    })


def analyze_emotions_batch(texts: List[str]) -> List[Dict[str, Any]]:
    """
    Analiza emociones de una lista de textos.
    
    Args:
        texts: Lista de textos
    
    Returns:
        Lista de diccionarios con análisis de emociones
    """
    return [analyze_emotions(text) for text in texts]


def get_user_emotional_state(user_texts: List[str]) -> Dict[str, Any]:
    """
    Determina el estado emocional general de un usuario basado en múltiples textos.
    
    Args:
        user_texts: Lista de textos del usuario
    
    Returns:
        Diccionario con estado emocional agregado
    """
    if not user_texts:
        return {
            'dominant_emotion': None,
            'emotion_distribution': {},
            'confidence': 0.0,
            'recommendation_rules': {}
        }
    
    # Analizar todos los textos
    all_emotions = [analyze_emotions(text) for text in user_texts]
    
    # Agregar emociones dominantes
    dominant_emotions = [e['dominant_emotion'] for e in all_emotions if e['dominant_emotion']]
    
    if not dominant_emotions:
        return {
            'dominant_emotion': None,
            'emotion_distribution': {},
            'confidence': 0.0,
            'recommendation_rules': {}
        }
    
    # Contar frecuencia de emociones
    emotion_counter = Counter(dominant_emotions)
    total = len(dominant_emotions)
    
    emotion_distribution = {
        emotion: round(count / total, 3) 
        for emotion, count in emotion_counter.items()
    }
    
    # Emoción más frecuente
    most_common_emotion = emotion_counter.most_common(1)[0][0]
    
    # Obtener reglas de recomendación
    recommendation_rules = get_emotion_recommendation_rules(most_common_emotion)
    
    # Calcular confianza promedio
    avg_confidence = sum(e['confidence'] for e in all_emotions) / len(all_emotions)
    
    return {
        'dominant_emotion': most_common_emotion,
        'emotion_distribution': emotion_distribution,
        'confidence': round(avg_confidence, 3),
        'recommendation_rules': recommendation_rules
    }


