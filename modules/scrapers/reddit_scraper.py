"""
Scraper de Reddit
=================
Recolecta comentarios y posts de Reddit usando la API pública.
"""

import requests
from typing import List, Dict, Optional, Any
from datetime import datetime
import time


def get_reddit_comments(query: str, subreddit: str = "travel", limit: int = 100) -> List[Dict[str, Any]]:
    """
    Obtiene comentarios y posts de Reddit relacionados con una consulta.
    
    Args:
        query: Término de búsqueda
        subreddit: Subreddit donde buscar (default: "travel")
        limit: Número máximo de resultados
    
    Returns:
        Lista de diccionarios con posts y comentarios de Reddit
    """
    results = []
    
    try:
        # Reddit API pública (sin autenticación para búsquedas básicas)
        # Formato: https://www.reddit.com/r/{subreddit}/search.json
        url = f"https://www.reddit.com/r/{subreddit}/search.json"
        
        # User-Agent obligatorio para Reddit API
        headers = {
            'User-Agent': 'CuscoRecommender/1.0 by fssfgfgu@gmail.com',
            'Accept': 'application/json'
        }
        
        params = {
            'q': query,
            'limit': min(limit, 100),  # Reddit limita a 100
            'sort': 'relevance',
            'restrict_sr': 'true'
        }
        
        response = requests.get(url, headers=headers, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        
        # Procesar posts
        for post in data.get('data', {}).get('children', []):
            post_data = post.get('data', {})
            
            # Información del post
            results.append({
                'source': 'reddit',
                'type': 'post',
                'subreddit': post_data.get('subreddit', ''),
                'title': post_data.get('title', ''),
                'text': post_data.get('selftext', ''),
                'username': post_data.get('author', ''),
                'score': post_data.get('score', 0),
                'upvote_ratio': post_data.get('upvote_ratio', 0),
                'num_comments': post_data.get('num_comments', 0),
                'created_utc': datetime.fromtimestamp(post_data.get('created_utc', 0)).isoformat() if post_data.get('created_utc') else None,
                'url': post_data.get('url', ''),
                'permalink': f"https://reddit.com{post_data.get('permalink', '')}",
                'scraped_at': datetime.now().isoformat(),
                'query': query
            })
            
            # Obtener comentarios del post
            post_id = post_data.get('id')
            if post_id:
                comments = get_reddit_post_comments(post_id, subreddit)
                results.extend(comments)
        
        # Rate limiting: Reddit permite 60 requests por minuto
        time.sleep(1)
        
    except requests.exceptions.RequestException as e:
        print(f"Error obteniendo datos de Reddit: {e}")
    except Exception as e:
        print(f"Error procesando datos de Reddit: {e}")
    
    return results


def get_reddit_post_comments(post_id: str, subreddit: str, limit: int = 50) -> List[Dict[str, Any]]:
    """
    Obtiene comentarios de un post específico de Reddit.
    
    Args:
        post_id: ID del post
        subreddit: Subreddit del post
        limit: Número máximo de comentarios
    
    Returns:
        Lista de comentarios
    """
    comments = []
    
    try:
        url = f"https://www.reddit.com/r/{subreddit}/comments/{post_id}.json"
        
        # User-Agent obligatorio para Reddit API
        headers = {
            'User-Agent': 'CuscoRecommender/1.0 by fssfgfgu@gmail.com',
            'Accept': 'application/json'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        
        # La respuesta tiene dos elementos: [post_data, comments_data]
        if len(data) > 1:
            comments_data = data[1].get('data', {}).get('children', [])
            
            def extract_comments(children, depth=0):
                """Extrae comentarios recursivamente"""
                for child in children:
                    if child.get('kind') == 't1':  # t1 = comment
                        comment_data = child.get('data', {})
                        
                        # Solo comentarios con texto
                        if comment_data.get('body') and comment_data.get('body') != '[deleted]':
                            comments.append({
                                'source': 'reddit',
                                'type': 'comment',
                                'subreddit': subreddit,
                                'post_id': post_id,
                                'comment_id': comment_data.get('id', ''),
                                'text': comment_data.get('body', ''),
                                'username': comment_data.get('author', ''),
                                'score': comment_data.get('score', 0),
                                'created_utc': datetime.fromtimestamp(comment_data.get('created_utc', 0)).isoformat() if comment_data.get('created_utc') else None,
                                'depth': depth,
                                'scraped_at': datetime.now().isoformat()
                            })
                        
                        # Comentarios anidados
                        if comment_data.get('replies'):
                            replies_data = comment_data['replies'].get('data', {}).get('children', [])
                            extract_comments(replies_data, depth + 1)
            
            extract_comments(comments_data[:limit])
        
    except Exception as e:
        print(f"Error obteniendo comentarios del post {post_id}: {e}")
    
    return comments


def get_reddit_hot_posts(subreddit: str = "travel", limit: int = 25) -> List[Dict[str, Any]]:
    """
    Obtiene los posts más populares de un subreddit.
    
    Args:
        subreddit: Nombre del subreddit
        limit: Número máximo de posts
    
    Returns:
        Lista de posts populares
    """
    results = []
    
    try:
        url = f"https://www.reddit.com/r/{subreddit}/hot.json"
        
        # User-Agent obligatorio para Reddit API
        headers = {
            'User-Agent': 'CuscoRecommender/1.0 by fssfgfgu@gmail.com',
            'Accept': 'application/json'
        }
        
        params = {'limit': min(limit, 100)}
        
        response = requests.get(url, headers=headers, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        
        for post in data.get('data', {}).get('children', []):
            post_data = post.get('data', {})
            
            results.append({
                'source': 'reddit',
                'type': 'post',
                'subreddit': post_data.get('subreddit', ''),
                'title': post_data.get('title', ''),
                'text': post_data.get('selftext', ''),
                'username': post_data.get('author', ''),
                'score': post_data.get('score', 0),
                'upvote_ratio': post_data.get('upvote_ratio', 0),
                'num_comments': post_data.get('num_comments', 0),
                'created_utc': datetime.fromtimestamp(post_data.get('created_utc', 0)).isoformat() if post_data.get('created_utc') else None,
                'url': post_data.get('url', ''),
                'permalink': f"https://reddit.com{post_data.get('permalink', '')}",
                'scraped_at': datetime.now().isoformat(),
                'query': 'hot_posts'
            })
        
        time.sleep(1)
        
    except Exception as e:
        print(f"Error obteniendo posts populares de Reddit: {e}")
    
    return results

