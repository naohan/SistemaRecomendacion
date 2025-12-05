"""
Módulo Enfocado en Cusco - Machu Picchu
========================================
Funciones específicas para recolectar datos de la región de Cusco y Machu Picchu.
"""

import os
from typing import List, Dict, Any, Optional
from spark_data_pipeline import get_weather, get_overpass_places, get_wikipedia_description
from modules.scrapers.reddit_scraper import get_reddit_comments, get_reddit_hot_posts
from modules.scrapers.twitter_scraper import get_twitter_posts
from modules.scrapers.meetup_scraper import get_meetup_events, get_meetup_events_by_topic
from modules.scrapers.eventbrite_scraper import get_eventbrite_events

# Coordenadas de Cusco y Machu Picchu
CUSCO_LAT = -13.5319
CUSCO_LON = -71.9675
MACHU_PICCHU_LAT = -13.1631
MACHU_PICCHU_LON = -72.5450
SACRED_VALLEY_LAT = -13.3081
SACRED_VALLEY_LON = -72.1167


def get_cusco_weather() -> Dict[str, Any]:
    """
    Obtiene datos del clima en Machu Picchu usando OpenWeather.
    
    Returns:
        Diccionario con datos del clima
    """
    return get_weather(MACHU_PICCHU_LAT, MACHU_PICCHU_LON)


def get_cusco_forecast() -> Dict[str, Any]:
    """
    Obtiene pronóstico del clima para Cusco/Machu Picchu.
    Nota: Implementación básica - OpenWeather OneCall incluye forecast.
    """
    weather_data = get_cusco_weather()
    if weather_data:
        # El OneCall API incluye forecast en la respuesta
        return weather_data
    return {}


def get_osm_tourism_cusco(radius: int = 50000) -> List[Dict[str, Any]]:
    """
    Obtiene lugares turísticos de Cusco y Machu Picchu desde OpenStreetMap.
    
    Args:
        radius: Radio de búsqueda en metros (default: 50km para cubrir toda la región)
    
    Returns:
        Lista de lugares turísticos
    """
    all_places = []
    
    # Buscar en Machu Picchu
    places_mp = get_overpass_places(MACHU_PICCHU_LAT, MACHU_PICCHU_LON, radius=radius)
    all_places.extend(places_mp)
    
    # Buscar en Cusco
    places_cusco = get_overpass_places(CUSCO_LAT, CUSCO_LON, radius=radius)
    all_places.extend(places_cusco)
    
    # Buscar en Valle Sagrado
    places_valley = get_overpass_places(SACRED_VALLEY_LAT, SACRED_VALLEY_LON, radius=radius)
    all_places.extend(places_valley)
    
    # Filtrar y categorizar lugares relevantes
    tourism_keywords = [
        'viewpoint', 'archaeological_site', 'attraction', 'museum',
        'ruins', 'monument', 'temple', 'fortress', 'hiking', 'trekking'
    ]
    
    filtered_places = []
    seen_ids = set()
    
    for place in all_places:
        place_id = place.get('osm_id')
        if place_id and place_id in seen_ids:
            continue
        seen_ids.add(place_id)
        
        # Filtrar por categorías relevantes
        category = place.get('category', '').lower()
        tourism = place.get('tourism', '').lower()
        name = place.get('name', '').lower()
        
        is_relevant = (
            any(kw in category for kw in tourism_keywords) or
            any(kw in tourism for kw in tourism_keywords) or
            any(kw in name for kw in ['machu', 'picchu', 'cusco', 'cusco', 'sacred', 'valley', 'sagrado', 'ollantaytambo', 'aguas calientes'])
        )
        
        if is_relevant:
            place['region'] = 'cusco_machupicchu'
            filtered_places.append(place)
    
    return filtered_places


def load_geonames_cusco(spark, file_path: str = "PE.txt") -> Any:
    """
    Carga GeoNames filtrado por región de Cusco.
    
    Args:
        spark: Sesión de Spark
        file_path: Ruta al archivo PE.txt
    
    Returns:
        DataFrame Spark con lugares de Cusco
    """
    from spark_data_pipeline import load_geonames_spark
    
    # Cargar todos los GeoNames
    df_all = load_geonames_spark(spark, file_path)
    
    # Filtrar por región de Cusco (coordenadas aproximadas)
    # Cusco: lat -13.0 a -14.0, lon -72.0 a -71.0
    # Machu Picchu: lat -13.0 a -13.3, lon -72.4 a -72.7
    from pyspark.sql.functions import col
    
    # CORREGIDO: usar & en lugar de and_()
    df_cusco = df_all.filter(
        (col("latitude") >= -14.5) &
        (col("latitude") <= -12.5) &
        (col("longitude") >= -73.0) &
        (col("longitude") <= -71.0)
    )
    
    # Filtrar por nombres relevantes
    cusco_keywords = ['cusco', 'cusco', 'machu', 'picchu', 'ollantaytambo', 
                      'aguas calientes', 'urubamba', 'pisac', 'chinchero',
                      'sagrado', 'sacred', 'valley', 'valle']
    
    from pyspark.sql.functions import lower, col as spark_col
    
    name_filter = None
    for keyword in cusco_keywords:
        condition = lower(spark_col("name")).contains(keyword) | \
                   lower(spark_col("asciiname")).contains(keyword)
        if name_filter is None:
            name_filter = condition
        else:
            name_filter = name_filter | condition
    
    # CORREGIDO: usar is not None en lugar de evaluación booleana
    if name_filter is not None:
        df_cusco = df_cusco.filter(name_filter)
    
    return df_cusco


def get_wikipedia_cusco_places() -> List[Dict[str, Any]]:
    """
    Obtiene descripciones de Wikipedia para lugares clave de Cusco/Machu Picchu.
    
    Returns:
        Lista de descripciones de Wikipedia
    """
    places = [
        "Machu Picchu",
        "Cusco",
        "Ollantaytambo",
        "Valle Sagrado de los Incas",
        "Aguas Calientes",
        "Intihuatana",
        "Templo del Sol",
        "Sacsayhuamán"
    ]
    
    descriptions = []
    
    for place in places:
        try:
            # Usar coordenadas según el lugar
            if "Machu Picchu" in place or "Intihuatana" in place or "Templo del Sol" in place:
                lat, lon = MACHU_PICCHU_LAT, MACHU_PICCHU_LON
            elif "Cusco" in place or "Sacsayhuamán" in place:
                lat, lon = CUSCO_LAT, CUSCO_LON
            elif "Ollantaytambo" in place or "Valle Sagrado" in place:
                lat, lon = SACRED_VALLEY_LAT, SACRED_VALLEY_LON
            else:
                lat, lon = None, None
            
            wiki_data = get_wikipedia_description(place, lat, lon)
            if wiki_data:
                wiki_data['place_name'] = place
                descriptions.append(wiki_data)
        except Exception as e:
            print(f"Error obteniendo Wikipedia para {place}: {e}")
            continue
    
    return descriptions


def get_reddit_cusco() -> List[Dict[str, Any]]:
    """
    Recolecta comentarios de Reddit sobre Cusco y Machu Picchu.
    
    Returns:
        Lista de posts y comentarios de Reddit
    """
    queries = [
        "Machu Picchu",
        "Cusco travel",
        "Sacred Valley",
        "Cusco Peru",
        "Machu Picchu tips"
    ]
    
    all_data = []
    
    for query in queries:
        try:
            comments = get_reddit_comments(query, subreddit="travel", limit=25)
            all_data.extend(comments)
        except Exception as e:
            print(f"Error obteniendo Reddit para '{query}': {e}")
            continue
    
    return all_data


def get_twitter_cusco() -> List[Dict[str, Any]]:
    """
    Recolecta tweets sobre Cusco y Machu Picchu.
    
    Returns:
        Lista de tweets
    """
    queries = [
        "#MachuPicchu",
        "#Cusco",
        "Machu Picchu",
        "Cusco travel",
        "Sacred Valley Peru"
    ]
    
    all_tweets = []
    
    for query in queries:
        try:
            tweets = get_twitter_posts(query, max_results=50)
            all_tweets.extend(tweets)
        except Exception as e:
            print(f"Error obteniendo Twitter para '{query}': {e}")
            continue
    
    return all_tweets


def get_meetup_cusco_events() -> List[Dict[str, Any]]:
    """
    Recolecta eventos de Meetup en Cusco.
    
    Returns:
        Lista de eventos de Meetup
    """
    all_events = []
    
    try:
        # Eventos generales en Cusco
        events = get_meetup_events(lat=CUSCO_LAT, lon=CUSCO_LON, radius=50, max_results=50)
        all_events.extend(events)
    except Exception as e:
        print(f"Error obteniendo eventos Meetup: {e}")
    
    # Eventos por temas relevantes
    topics = ["travel", "photography", "hiking", "culture"]
    for topic in topics:
        try:
            topic_events = get_meetup_events_by_topic(topic, lat=CUSCO_LAT, lon=CUSCO_LON, max_results=10)
            all_events.extend(topic_events)
        except Exception as e:
            print(f"Error obteniendo eventos de '{topic}': {e}")
            continue
    
    return all_events


def get_eventbrite_cusco_events() -> List[Dict[str, Any]]:
    """
    Recolecta eventos de Eventbrite en Cusco.
    
    Returns:
        Lista de eventos de Eventbrite
    """
    locations = [
        "Cusco, Peru",
        "Machu Picchu, Peru",
        "Sacred Valley, Peru"
    ]
    
    all_events = []
    
    for location in locations:
        try:
            events = get_eventbrite_events(location=location, max_results=50)
            all_events.extend(events)
        except Exception as e:
            print(f"Error obteniendo eventos Eventbrite para {location}: {e}")
            continue
    
    return all_events

