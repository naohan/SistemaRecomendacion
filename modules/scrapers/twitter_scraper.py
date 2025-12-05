"""
Scraper de Twitter/X
====================
Recolecta tweets usando la API de Twitter/X.
Requiere tokens de autenticación desde variables de entorno.
"""

import os
import requests
from typing import List, Dict, Optional, Any
from datetime import datetime
import base64
import time


def get_twitter_bearer_token() -> Optional[str]:
    """
    Obtiene el Bearer Token de Twitter desde variables de entorno.
    
    Soporta múltiples métodos:
    1. TWITTER_BEARER_TOKEN (directo)
    2. TWITTER_ACCESS_TOKEN + TWITTER_ACCESS_SECRET (OAuth 1.0a)
    3. TWITTER_API_KEY + TWITTER_API_SECRET (OAuth 2.0)
    
    Returns:
        Bearer token o None si no está configurado
    """
    # Método 1: Bearer Token directo
    bearer_token = os.getenv("TWITTER_BEARER_TOKEN")
    if bearer_token:
        return bearer_token
    
    # Método 2: API Key + Secret (OAuth 2.0) - Generar Bearer Token automáticamente
    api_key = os.getenv("TWITTER_API_KEY")
    api_secret = os.getenv("TWITTER_API_SECRET")
    
    if api_key and api_secret:
        # Generar Bearer Token
        credentials = f"{api_key}:{api_secret}"
        encoded_credentials = base64.b64encode(credentials.encode()).decode()
        
        try:
            response = requests.post(
                "https://api.twitter.com/oauth2/token",
                headers={
                    "Authorization": f"Basic {encoded_credentials}",
                    "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"
                },
                data="grant_type=client_credentials",
                timeout=10
            )
            response.raise_for_status()
            bearer_token = response.json().get("access_token")
            return bearer_token
        except Exception as e:
            print(f"⚠ Error generando Bearer Token desde API keys: {e}")
    
    # Método 3: Access Token + Secret (OAuth 1.0a) - NO funciona con API v2
    # Los Access Token/Secret que tienes son para OAuth 1.0a (API v1.1)
    # Twitter API v2 requiere Bearer Token (OAuth 2.0)
    access_token = os.getenv("TWITTER_ACCESS_TOKEN")
    access_secret = os.getenv("TWITTER_ACCESS_SECRET")
    
    if access_token and access_secret:
        print("⚠ Twitter Access Token/Secret encontrados")
        print("  Estos tokens son para OAuth 1.0a (API v1.1)")
        print("  Twitter API v2 requiere Bearer Token (OAuth 2.0)")
        print("  Obtener Bearer Token desde: https://developer.x.com/en/portal/projects")
        print("  O configurar TWITTER_API_KEY y TWITTER_API_SECRET")
    
    return None


def get_twitter_posts(query: str, max_results: int = 100) -> List[Dict[str, Any]]:
    """
    Obtiene tweets relacionados con una consulta usando Twitter API v2.
    
    Soporta autenticación con:
    - Bearer Token (TWITTER_BEARER_TOKEN)
    - OAuth 1.0a (TWITTER_ACCESS_TOKEN + TWITTER_ACCESS_SECRET)
    - OAuth 2.0 (TWITTER_API_KEY + TWITTER_API_SECRET)
    
    Args:
        query: Término de búsqueda o hashtag
        max_results: Número máximo de tweets (máx 100 por request)
    
    Returns:
        Lista de diccionarios con información de tweets
    """
    tweets = []
    
    # Obtener Bearer Token
    bearer_token = get_twitter_bearer_token()
    
    # Si no hay Bearer Token, informar al usuario
    if not bearer_token:
        access_token = os.getenv("TWITTER_ACCESS_TOKEN")
        access_secret = os.getenv("TWITTER_ACCESS_SECRET")
        
        if not access_token or not access_secret:
            print("⚠ Advertencia: Tokens de Twitter no configurados")
            print("  Para Twitter API v2 se requiere TWITTER_BEARER_TOKEN")
            print("  Obtener desde: https://developer.x.com/en/portal/projects")
            return tweets
        else:
            print("⚠ Access Token encontrado pero Twitter API v2 requiere Bearer Token")
            print("  Obtener Bearer Token desde el portal de desarrolladores")
            return tweets
    
    try:
        # Twitter API v2 endpoint
        url = "https://api.twitter.com/2/tweets/search/recent"
        
        # Twitter API v2 requiere Bearer Token
        if not bearer_token:
            print("⚠ Bearer Token no disponible - no se pueden obtener tweets")
            return tweets
        
        headers = {
            "Authorization": f"Bearer {bearer_token}",
            "Content-Type": "application/json"
        }
        
        params = {
            "query": query,
            "max_results": min(max_results, 100),
            "tweet.fields": "created_at,author_id,public_metrics,geo,lang",
            "user.fields": "username,name,verified",
            "expansions": "author_id"
        }
        
        response = requests.get(url, headers=headers, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        
        # Mapear usuarios
        users = {}
        if 'includes' in data and 'users' in data['includes']:
            for user in data['includes']['users']:
                users[user['id']] = user
        
        # Procesar tweets
        for tweet in data.get('data', []):
            author_id = tweet.get('author_id')
            author = users.get(author_id, {}) if author_id else {}
            
            tweets.append({
                'source': 'twitter',
                'tweet_id': tweet.get('id', ''),
                'text': tweet.get('text', ''),
                'username': author.get('username', ''),
                'author_name': author.get('name', ''),
                'verified': author.get('verified', False),
                'created_at': tweet.get('created_at', ''),
                'like_count': tweet.get('public_metrics', {}).get('like_count', 0),
                'retweet_count': tweet.get('public_metrics', {}).get('retweet_count', 0),
                'reply_count': tweet.get('public_metrics', {}).get('reply_count', 0),
                'quote_count': tweet.get('public_metrics', {}).get('quote_count', 0),
                'lang': tweet.get('lang', ''),
                'geo': tweet.get('geo', {}),
                'query': query,
                'scraped_at': datetime.now().isoformat()
            })
        
        # Rate limiting: Twitter API v2 tiene límites estrictos
        time.sleep(2)
        
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 401:
            print("❌ Error de autenticación en Twitter API. Verificar tokens.")
        elif e.response.status_code == 429:
            print("⚠ Rate limit alcanzado en Twitter API. Esperar antes de reintentar.")
        else:
            print(f"Error HTTP obteniendo tweets: {e}")
    except requests.exceptions.RequestException as e:
        print(f"Error de conexión obteniendo tweets: {e}")
    except Exception as e:
        print(f"Error procesando tweets: {e}")
    
    return tweets


def get_twitter_user_timeline(username: str, max_results: int = 100) -> List[Dict[str, Any]]:
    """
    Obtiene tweets del timeline de un usuario específico.
    
    Args:
        username: Nombre de usuario de Twitter (sin @)
        max_results: Número máximo de tweets
    
    Returns:
        Lista de tweets del usuario
    """
    tweets = []
    
    bearer_token = get_twitter_bearer_token()
    
    if not bearer_token:
        return tweets
    
    try:
        # Primero obtener user_id desde username
        user_url = "https://api.twitter.com/2/users/by/username/" + username
        
        headers = {
            "Authorization": f"Bearer {bearer_token}",
            "Content-Type": "application/json"
        }
        
        response = requests.get(user_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        user_data = response.json()
        user_id = user_data.get('data', {}).get('id')
        
        if not user_id:
            return tweets
        
        # Obtener tweets del usuario
        timeline_url = f"https://api.twitter.com/2/users/{user_id}/tweets"
        
        params = {
            "max_results": min(max_results, 100),
            "tweet.fields": "created_at,public_metrics,geo,lang"
        }
        
        response = requests.get(timeline_url, headers=headers, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        
        for tweet in data.get('data', []):
            tweets.append({
                'source': 'twitter',
                'tweet_id': tweet.get('id', ''),
                'text': tweet.get('text', ''),
                'username': username,
                'created_at': tweet.get('created_at', ''),
                'like_count': tweet.get('public_metrics', {}).get('like_count', 0),
                'retweet_count': tweet.get('public_metrics', {}).get('retweet_count', 0),
                'reply_count': tweet.get('public_metrics', {}).get('reply_count', 0),
                'lang': tweet.get('lang', ''),
                'scraped_at': datetime.now().isoformat()
            })
        
        time.sleep(2)
        
    except Exception as e:
        print(f"Error obteniendo timeline de usuario: {e}")
    
    return tweets

