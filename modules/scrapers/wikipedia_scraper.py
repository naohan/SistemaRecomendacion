"""
Scraper de Wikipedia
====================
Obtiene información de lugares desde Wikipedia/MediaWiki API.
Compatible con pandas (sin Spark).
"""

import requests
from typing import Dict, Any, Optional, List
import time


def get_wikipedia_description(place_name: str, lat: Optional[float] = None, 
                              lon: Optional[float] = None) -> Optional[Dict[str, Any]]:
    """
    Obtiene descripción de un lugar desde Wikipedia/MediaWiki API.
    
    Args:
        place_name: Nombre del lugar
        lat: Latitud (opcional, para búsqueda geográfica)
        lon: Longitud (opcional, para búsqueda geográfica)
    
    Returns:
        Diccionario con información de Wikipedia o None
    """
    try:
        # Buscar por nombre
        search_url = "https://es.wikipedia.org/w/api.php"
        search_params = {
            "action": "query",
            "format": "json",
            "list": "search",
            "srsearch": place_name,
            "srlimit": 1
        }
        
        # User-Agent obligatorio para Wikipedia API
        headers = {
            "User-Agent": "CuscoTourismRecommender/1.0 (fssfgfgu@gmail.com)"
        }
        
        response = requests.get(search_url, params=search_params, headers=headers, timeout=10)
        response.raise_for_status()
        
        search_data = response.json()
        search_results = search_data.get("query", {}).get("search", [])
        
        if not search_results:
            return None
        
        page_title = search_results[0].get("title")
        
        # Obtener extracto de la página
        extract_params = {
            "action": "query",
            "format": "json",
            "titles": page_title,
            "prop": "extracts|coordinates|info",
            "exintro": True,
            "explaintext": True,
            "exchars": 500,
            "inprop": "url"
        }
        
        response = requests.get(search_url, params=extract_params, headers=headers, timeout=10)
        response.raise_for_status()
        
        extract_data = response.json()
        pages = extract_data.get("query", {}).get("pages", {})
        
        if not pages:
            return None
        
        page_id = list(pages.keys())[0]
        page_data = pages[page_id]
        
        # Extraer información
        extract = page_data.get("extract", "")
        coordinates = page_data.get("coordinates", [])
        fullurl = page_data.get("fullurl", "")
        
        wikipedia_info = {
            "title": page_data.get("title", place_name),
            "extract": extract,
            "url": fullurl,
            "page_id": page_id,
            "place_name": place_name
        }
        
        # Agregar coordenadas si están disponibles
        if coordinates:
            wikipedia_info["latitude"] = coordinates[0].get("lat")
            wikipedia_info["longitude"] = coordinates[0].get("lon")
        elif lat and lon:
            wikipedia_info["latitude"] = lat
            wikipedia_info["longitude"] = lon
        
        return wikipedia_info
        
    except requests.exceptions.RequestException as e:
        print(f"Error obteniendo datos de Wikipedia para '{place_name}': {e}")
        return None
    except Exception as e:
        print(f"Error procesando datos de Wikipedia: {e}")
        return None


def get_wikipedia_descriptions_batch(place_names: List[str], 
                                     delay: float = 1.0) -> List[Dict[str, Any]]:
    """
    Obtiene descripciones de Wikipedia para múltiples lugares.
    
    Args:
        place_names: Lista de nombres de lugares
        delay: Tiempo de espera entre solicitudes (rate limiting)
    
    Returns:
        Lista de diccionarios con información de Wikipedia
    """
    descriptions = []
    
    for place_name in place_names:
        try:
            wiki_data = get_wikipedia_description(place_name)
            if wiki_data:
                descriptions.append(wiki_data)
            time.sleep(delay)  # Rate limiting
        except Exception as e:
            print(f"Error obteniendo Wikipedia para {place_name}: {e}")
            continue
    
    return descriptions


def get_wikipedia_for_cusco_places() -> List[Dict[str, Any]]:
    """
    Obtiene descripciones de Wikipedia para lugares clave de Cusco/Machu Picchu.
    
    Returns:
        Lista de descripciones de Wikipedia
    """
    places = [
        ("Machu Picchu", -13.1631, -72.5450),
        ("Cusco", -13.5319, -71.9675),
        ("Ollantaytambo", -13.2581, -72.2633),
        ("Valle Sagrado de los Incas", -13.2581, -72.2633),
        ("Sacsayhuamán", -13.5089, -71.9819),
        ("Aguas Calientes", -13.1547, -72.5256),
        ("Intihuatana", -13.1631, -72.5450),
        ("Templo del Sol", -13.1631, -72.5450),
        ("Pisac", -13.4217, -71.8444),
        ("Moray", -13.3297, -72.1975),
        ("Salineras de Maras", -13.3333, -72.1833),
        ("Montaña Vinicunca", -13.7878, -71.3314),
        ("Montaña Arcoíris", -13.7878, -71.3314),
    ]
    
    descriptions = []
    
    print(f"\n[WIKIPEDIA] Obteniendo descripciones para {len(places)} lugares...")
    
    for place_name, lat, lon in places:
        try:
            wiki_data = get_wikipedia_description(place_name, lat, lon)
            if wiki_data:
                wiki_data['place_name'] = place_name
                wiki_data['latitude'] = lat
                wiki_data['longitude'] = lon
                descriptions.append(wiki_data)
                print(f"  ✓ {place_name}")
            time.sleep(1)  # Rate limiting
        except Exception as e:
            print(f"  ⚠ Error para {place_name}: {e}")
            continue
    
    print(f"  [OK] {len(descriptions)} descripciones obtenidas")
    return descriptions


def enrich_events_with_wikipedia(events: List[Dict[str, Any]], 
                                wikipedia_descriptions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Enriquece eventos con información de Wikipedia.
    
    Args:
        events: Lista de eventos
        wikipedia_descriptions: Lista de descripciones de Wikipedia
    
    Returns:
        Lista de eventos enriquecidos
    """
    # Crear diccionario de búsqueda rápida
    wiki_dict = {}
    for wiki in wikipedia_descriptions:
        place_name = wiki.get('place_name', '').lower()
        title = wiki.get('title', '').lower()
        wiki_dict[place_name] = wiki
        wiki_dict[title] = wiki
    
    # Enriquecer eventos
    enriched_events = []
    for event in events:
        event_name = event.get('name', '').lower()
        event_location = event.get('location', '').lower()
        
        # Buscar coincidencia
        wiki_data = None
        for key in [event_name, event_location]:
            if key in wiki_dict:
                wiki_data = wiki_dict[key]
                break
        
        # Agregar información de Wikipedia si se encontró
        if wiki_data:
            event['wikipedia_title'] = wiki_data.get('title')
            event['wikipedia_extract'] = wiki_data.get('extract', '')
            event['wikipedia_url'] = wiki_data.get('url', '')
        
        enriched_events.append(event)
    
    return enriched_events


