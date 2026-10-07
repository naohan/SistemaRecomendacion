"""
Análisis de Contexto Inteligente
==================================
Integra información de clima, eventos, accesibilidad y riesgos para contextualizar recomendaciones.
"""

import os
import requests
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import json
import sys

# Agregar path para importar módulos
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def get_weather_context(lat: float, lon: float, api_key: Optional[str] = None) -> Dict[str, Any]:
    """
    Obtiene contexto meteorológico para una ubicación.
    
    Args:
        lat: Latitud
        lon: Longitud
        api_key: API key de OpenWeather (opcional)
    
    Returns:
        Diccionario con contexto meteorológico
    """
    if api_key is None:
        api_key = os.getenv("OPENWEATHER_API_KEY")
    
    if not api_key:
        return {
            'has_weather': False,
            'weather_suitable': True,  # Por defecto, asumir que es adecuado
            'recommendations': []
        }
    
    try:
        # Usar Current Weather API (siempre disponible en plan free)
        url = "https://api.openweathermap.org/data/2.5/weather"
        params = {
            "lat": lat,
            "lon": lon,
            "appid": api_key,
            "units": "metric",
            "lang": "es"
        }
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        weather_main = data.get("weather", [{}])[0].get("main", "").lower()
        weather_desc = data.get("weather", [{}])[0].get("description", "").lower()
        temp = data.get("main", {}).get("temp", 0)
        wind_speed = data.get("wind", {}).get("speed", 0)
        rain = data.get("rain", {})
        snow = data.get("snow", {})
        
        # Determinar si el clima es adecuado para actividades al aire libre
        suitable_outdoor = True
        recommendations = []
        
        # Lluvia
        if weather_main in ['rain', 'drizzle', 'thunderstorm'] or 'lluvia' in weather_desc:
            suitable_outdoor = False
            recommendations.append({
                'type': 'weather',
                'message': 'Lluvia detectada - considerar actividades bajo techo',
                'suggested_activities': ['museums', 'temples', 'cultural_centers', 'indoor_tours'],
                'priority': 'high'
            })
        
        # Nieve
        if weather_main == 'snow' or 'nieve' in weather_desc:
            suitable_outdoor = False
            recommendations.append({
                'type': 'weather',
                'message': 'Nieve detectada - verificar accesibilidad de caminos',
                'suggested_activities': ['indoor_tours', 'museums', 'thermal_baths'],
                'priority': 'high'
            })
        
        # Viento fuerte
        if wind_speed > 15:  # m/s
            recommendations.append({
                'type': 'weather',
                'message': 'Viento fuerte - evitar áreas expuestas',
                'suggested_activities': ['sheltered_areas', 'indoor_tours'],
                'priority': 'medium'
            })
        
        # Temperatura extrema
        if temp < 5:
            recommendations.append({
                'type': 'weather',
                'message': 'Temperatura muy baja - llevar ropa abrigada',
                'suggested_activities': ['indoor_tours', 'thermal_baths'],
                'priority': 'medium'
            })
        elif temp > 30:
            recommendations.append({
                'type': 'weather',
                'message': 'Temperatura alta - hidratarse y buscar sombra',
                'suggested_activities': ['early_morning_tours', 'shaded_areas', 'water_activities'],
                'priority': 'medium'
            })
        
        return {
            'has_weather': True,
            'weather_main': weather_main,
            'weather_description': weather_desc,
            'temperature': temp,
            'humidity': data.get('main', {}).get('humidity'),
            'pressure': data.get('main', {}).get('pressure'),
            'wind_speed': wind_speed,
            'weather_suitable': suitable_outdoor,
            'recommendations': recommendations,
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"Error obteniendo contexto meteorológico: {e}")
        return {
            'has_weather': False,
            'weather_suitable': True,
            'recommendations': []
        }


def check_accessibility(item_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Verifica accesibilidad de un lugar/actividad.
    
    Args:
        item_info: Información del item (debe incluir coordenadas, tipo, etc.)
    
    Returns:
        Diccionario con información de accesibilidad
    """
    accessibility = {
        'accessible': True,
        'restrictions': [],
        'recommendations': []
    }
    
    # Verificar si hay información de cierre temporal
    if 'closed' in item_info or 'temporarily_closed' in item_info:
        accessibility['accessible'] = False
        accessibility['restrictions'].append('Lugar temporalmente cerrado')
        accessibility['recommendations'].append({
            'type': 'accessibility',
            'message': 'Este lugar está cerrado - buscar alternativas',
            'priority': 'high'
        })
    
    # Verificar si requiere reserva previa
    if item_info.get('requires_booking', False):
        accessibility['restrictions'].append('Requiere reserva previa')
        accessibility['recommendations'].append({
            'type': 'accessibility',
            'message': 'Verificar disponibilidad y hacer reserva',
            'priority': 'medium'
        })
    
    # Verificar dificultad física
    difficulty = item_info.get('difficulty', 'medium')
    if difficulty in ['hard', 'extreme']:
        accessibility['restrictions'].append(f'Dificultad: {difficulty}')
        accessibility['recommendations'].append({
            'type': 'accessibility',
            'message': 'Actividad de alta dificultad - verificar condición física',
            'priority': 'medium'
        })
    
    return accessibility


def get_event_context(location: str, date: Optional[datetime] = None) -> Dict[str, Any]:
    """
    Obtiene contexto de eventos culturales/festivales en una ubicación.
    
    Args:
        location: Nombre de la ubicación
        date: Fecha para buscar eventos (opcional, por defecto hoy)
    
    Returns:
        Diccionario con información de eventos
    """
    if date is None:
        date = datetime.now()
    
    # En una implementación real, esto consultaría APIs de eventos
    # Por ahora, retornamos estructura básica
    return {
        'has_events': False,
        'events': [],
        'recommendations': []
    }


def get_wikipedia_info_for_item(item_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Obtiene información de Wikipedia para un item si está disponible.
    
    Args:
        item_info: Información del item
    
    Returns:
        Diccionario con información de Wikipedia
    """
    wiki_info = {
        'has_wikipedia': False,
        'wikipedia_title': None,
        'wikipedia_extract': None,
        'wikipedia_url': None
    }
    
    # Verificar si ya tiene información de Wikipedia
    if item_info.get('wikipedia_title') or item_info.get('wikipedia_extract'):
        wiki_info['has_wikipedia'] = True
        wiki_info['wikipedia_title'] = item_info.get('wikipedia_title')
        wiki_info['wikipedia_extract'] = item_info.get('wikipedia_extract')
        wiki_info['wikipedia_url'] = item_info.get('wikipedia_url')
    else:
        # Intentar obtener de Wikipedia si tenemos nombre y coordenadas
        item_name = item_info.get('name') or item_info.get('item_name')
        lat = item_info.get('latitude')
        lon = item_info.get('longitude')
        
        if item_name and lat and lon:
            try:
                from modules.scrapers.wikipedia_scraper import get_wikipedia_description
                wiki_data = get_wikipedia_description(item_name, lat, lon)
                if wiki_data:
                    wiki_info['has_wikipedia'] = True
                    wiki_info['wikipedia_title'] = wiki_data.get('title')
                    wiki_info['wikipedia_extract'] = wiki_data.get('extract', '')[:200]  # Primeros 200 caracteres
                    wiki_info['wikipedia_url'] = wiki_data.get('url')
            except Exception as e:
                pass  # Silenciosamente fallar si no se puede obtener
    
    return wiki_info


def analyze_context_for_recommendation(
    item_info: Dict[str, Any],
    user_emotion: Optional[str] = None,
    weather_context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Analiza contexto completo para una recomendación específica.
    
    Args:
        item_info: Información del item a recomendar
        user_emotion: Emoción dominante del usuario (opcional)
        weather_context: Contexto meteorológico (opcional)
    
    Returns:
        Diccionario con análisis de contexto completo
    """
    context_analysis = {
        'suitable': True,
        'score_adjustment': 0.0,  # Ajuste al score de recomendación
        'reasons': [],
        'warnings': [],
        'recommendations': []
    }
    
    # Verificar accesibilidad
    accessibility = check_accessibility(item_info)
    if not accessibility['accessible']:
        context_analysis['suitable'] = False
        context_analysis['score_adjustment'] -= 2.0
        context_analysis['warnings'].extend(accessibility['restrictions'])
    
    # Verificar clima si es actividad al aire libre
    item_type = item_info.get('type', '').lower()
    is_outdoor = any(keyword in item_type for keyword in ['trekking', 'hiking', 'outdoor', 'tour', 'walk'])
    
    if is_outdoor and weather_context:
        if not weather_context.get('weather_suitable', True):
            context_analysis['score_adjustment'] -= 1.5
            context_analysis['reasons'].append('Clima no adecuado para actividad al aire libre')
            context_analysis['recommendations'].extend(weather_context.get('recommendations', []))
    
    # Ajustar según emoción del usuario
    if user_emotion:
        from modules.emotions.emotion_analyzer import get_emotion_recommendation_rules
        emotion_rules = get_emotion_recommendation_rules(user_emotion)
        
        # Verificar si la actividad coincide con preferencias emocionales
        preferred = emotion_rules.get('preferred_activities', [])
        avoided = emotion_rules.get('avoid_activities', [])
        
        item_tags = item_info.get('tags', []) or []
        item_name_lower = item_info.get('name', '').lower()
        
        # Verificar si coincide con preferencias
        matches_preference = any(
            pref in item_name_lower or any(pref in tag.lower() for tag in item_tags)
            for pref in preferred
        )
        
        if matches_preference:
            context_analysis['score_adjustment'] += 0.5
            context_analysis['reasons'].append(f'Alineado con estado emocional ({user_emotion})')
        
        # Verificar si debe evitarse
        matches_avoided = any(
            avoid in item_name_lower or any(avoid in tag.lower() for tag in item_tags)
            for avoid in avoided
        )
        
        if matches_avoided:
            context_analysis['score_adjustment'] -= 1.0
            context_analysis['reasons'].append(f'No recomendado para estado emocional ({user_emotion})')
    
    # Verificar rating/popularidad solo cuando el lugar trae una nota real
    rating = item_info.get('rating', None)
    if not isinstance(rating, (int, float)) or rating != rating:
        rating = None
    if rating is not None and rating >= 4.5:
        context_analysis['score_adjustment'] += 0.3
        context_analysis['reasons'].append('Lugar altamente valorado')
    elif rating is not None and rating < 3.0:
        context_analysis['score_adjustment'] -= 0.5
        context_analysis['warnings'].append('Rating bajo - verificar reseñas recientes')
    
    # Agregar información de Wikipedia
    wikipedia_info = get_wikipedia_info_for_item(item_info)
    if wikipedia_info.get('has_wikipedia'):
        context_analysis['score_adjustment'] += 0.2  # Bonus por tener información de Wikipedia
        context_analysis['reasons'].append('Información disponible en Wikipedia')
        context_analysis['wikipedia_info'] = wikipedia_info
    
    return context_analysis


def get_contextual_recommendations(
    items: List[Dict[str, Any]],
    user_emotion: Optional[str] = None,
    user_location: Optional[Dict[str, float]] = None
) -> List[Dict[str, Any]]:
    """
    Filtra y ajusta recomendaciones basándose en contexto.
    
    Args:
        items: Lista de items candidatos
        user_emotion: Emoción dominante del usuario
        user_location: Ubicación del usuario {'lat': float, 'lon': float}
    
    Returns:
        Lista de items con contexto aplicado
    """
    contextualized_items = []
    
    # Obtener contexto meteorológico si hay ubicación
    weather_context = None
    if user_location:
        weather_context = get_weather_context(
            user_location['lat'],
            user_location['lon']
        )
    
    for item in items:
        # Analizar contexto para este item
        context_analysis = analyze_context_for_recommendation(
            item,
            user_emotion=user_emotion,
            weather_context=weather_context
        )
        
        # Aplicar ajuste al score
        original_score = item.get('score', 0.0)
        adjusted_score = original_score + context_analysis['score_adjustment']
        
        # Crear item contextualizado
        contextualized_item = {
            **item,
            'contextual_score': max(0.0, adjusted_score),  # No permitir scores negativos
            'context_analysis': context_analysis,
            'suitable': context_analysis['suitable']
        }
        
        contextualized_items.append(contextualized_item)
    
    # Ordenar por score contextualizado
    contextualized_items.sort(key=lambda x: x['contextual_score'], reverse=True)
    
    return contextualized_items

