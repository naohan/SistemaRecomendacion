"""
Script de Prueba de APIs
========================
Verifica que todas las APIs funcionan correctamente después de las correcciones.
"""

import os
import sys

# Cargar tokens
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

import requests

print("=" * 80)
print("PRUEBA DE APIs CORREGIDAS")
print("=" * 80)

# 1. OpenWeather API 2.5
print("\n[1/4] Probando OpenWeather API 2.5...")
try:
    api_key = os.getenv("OPENWEATHER_API_KEY", "***REMOVED***")
    url = "https://api.openweathermap.org/data/2.5/onecall"
    params = {
        "lat": -13.1631,
        "lon": -72.5450,
        "appid": api_key,
        "units": "metric",
        "lang": "es"
    }
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()
    print(f"  [OK] OpenWeather funciona - Temp: {data.get('current', {}).get('temp', 'N/A')}°C")
except Exception as e:
    print(f"  [ERROR] Error: {e}")

# 2. Overpass (servidor alternativo)
print("\n[2/4] Probando Overpass (servidor alternativo)...")
try:
    query = """
    [out:json][timeout:25];
    (
      node["tourism"](around:10000,-13.1631,-72.5450);
    );
    out;
    """
    url = "https://overpass.kumi.systems/api/interpreter"
    headers = {
        'User-Agent': 'CuscoTourismRecommender/1.0',
        'Content-Type': 'application/x-www-form-urlencoded'
    }
    response = requests.post(url, data=query, headers=headers, timeout=30)
    response.raise_for_status()
    data = response.json()
    places_count = len(data.get('elements', []))
    print(f"  [OK] Overpass funciona - {places_count} lugares encontrados")
except Exception as e:
    print(f"  [ERROR] Error: {e}")

# 3. Wikipedia API (con User-Agent)
print("\n[3/4] Probando Wikipedia API (con User-Agent)...")
try:
    url = "https://es.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "format": "json",
        "list": "search",
        "srsearch": "Machu Picchu",
        "srlimit": 1
    }
    headers = {
        "User-Agent": "CuscoTourismRecommender/1.0 (fssfgfgu@gmail.com)"
    }
    response = requests.get(url, params=params, headers=headers, timeout=10)
    response.raise_for_status()
    data = response.json()
    results = data.get('query', {}).get('search', [])
    print(f"  [OK] Wikipedia funciona - {len(results)} resultados encontrados")
except Exception as e:
    print(f"  [ERROR] Error: {e}")

# 4. Verificar tokens
print("\n[4/4] Verificando tokens...")
tokens = {
    "OPENWEATHER_API_KEY": os.getenv("OPENWEATHER_API_KEY"),
    "TWITTER_ACCESS_TOKEN": os.getenv("TWITTER_ACCESS_TOKEN"),
    "EVENTBRITE_PRIVATE_TOKEN": os.getenv("EVENTBRITE_PRIVATE_TOKEN")
}

for key, value in tokens.items():
    if value:
        print(f"  [OK] {key}: Configurado")
    else:
        print(f"  [FALTA] {key}: No configurado")

print("\n" + "=" * 80)
print("PRUEBA COMPLETADA")
print("=" * 80)

