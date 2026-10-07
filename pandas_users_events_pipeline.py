"""
Pipeline Alternativo: Usuarios, Comentarios y Eventos (SIN SPARK)
==================================================================
Versión alternativa usando pandas en lugar de Spark.
Útil cuando Spark tiene problemas de configuración en Windows.

Este pipeline hace lo mismo que spark_users_events_pipeline.py pero sin Spark.
"""

import os
import sys
from typing import List, Dict, Any, Optional
from datetime import datetime
import pandas as pd
import json

# Configurar encoding UTF-8 para Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except:
        pass

# Cargar tokens desde .env si existe
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Agregar módulos al path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Importar scrapers
from modules.scrapers.tripadvisor_scraper import scrape_tripadvisor_search
from modules.scrapers.reddit_scraper import get_reddit_comments, get_reddit_hot_posts
from modules.scrapers.twitter_scraper import get_twitter_posts
from modules.scrapers.meetup_scraper import get_meetup_events, get_meetup_events_by_topic
from modules.scrapers.eventbrite_scraper import get_eventbrite_events
from modules.scrapers.wikipedia_scraper import get_wikipedia_for_cusco_places, enrich_events_with_wikipedia

# Importar análisis de sentimientos
from modules.sentiment.sentiment_analyzer import analyze_sentiment_simple


def collect_tripadvisor_data(queries: List[str] = None) -> List[Dict[str, Any]]:
    """Recolecta datos de TripAdvisor."""
    if queries is None:
        queries = ["Machu Picchu", "Cusco", "Lima", "Arequipa"]
    
    all_reviews = []
    
    print("\n[1/5] Recolectando datos de TripAdvisor...")
    for query in queries:
        print(f"  Buscando: {query}")
        try:
            reviews = scrape_tripadvisor_search(query, location="Peru", max_results=5)
            all_reviews.extend(reviews)
            print(f"    [OK] {len(reviews)} reseñas encontradas")
        except Exception as e:
            print(f"    [ERROR] Error en búsqueda de TripAdvisor: {e}")
    
    print(f"  Total reseñas TripAdvisor: {len(all_reviews)}")
    return all_reviews


def collect_reddit_data(queries: List[str] = None) -> List[Dict[str, Any]]:
    """Recolecta datos de Reddit enfocados en Cusco/Machu Picchu."""
    if queries is None:
        queries = ["Machu Picchu", "Cusco travel", "Sacred Valley", "Cusco Peru", "Machu Picchu tips"]
    
    all_data = []
    
    print("\n[2/5] Recolectando datos de Reddit...")
    for query in queries:
        print(f"  Buscando: {query}")
        try:
            comments = get_reddit_comments(query, subreddit="travel", limit=25)
            all_data.extend(comments)
            print(f"    [OK] {len(comments)} posts/comentarios encontrados")
        except Exception as e:
            print(f"    [ERROR] Error: {e}")
    
    # También obtener posts populares
    try:
        hot_posts = get_reddit_hot_posts(subreddit="travel", limit=10)
        all_data.extend(hot_posts)
        print(f"  [OK] {len(hot_posts)} posts populares encontrados")
    except Exception as e:
        print(f"  [ERROR] Error obteniendo posts populares: {e}")
    
    print(f"  Total datos Reddit: {len(all_data)}")
    return all_data


def collect_twitter_data(queries: List[str] = None) -> List[Dict[str, Any]]:
    """Recolecta datos de Twitter/X enfocados en Cusco/Machu Picchu."""
    if queries is None:
        queries = ["#MachuPicchu", "#Cusco", "Machu Picchu", "Cusco travel", "Sacred Valley Peru"]
    
    all_tweets = []
    
    print("\n[3/5] Recolectando datos de Twitter...")
    
    # Verificar tokens
    bearer_token = os.getenv("TWITTER_BEARER_TOKEN")
    if not bearer_token:
        print("  [WARN] TWITTER_BEARER_TOKEN no configurado")
        print("  Omitiendo recolección de Twitter")
        return all_tweets
    
    for query in queries:
        print(f"  Buscando: {query}")
        try:
            tweets = get_twitter_posts(query, max_results=20)
            all_tweets.extend(tweets)
            print(f"    [OK] {len(tweets)} tweets encontrados")
        except Exception as e:
            print(f"    [ERROR] Error: {e}")
    
    print(f"  Total tweets: {len(all_tweets)}")
    return all_tweets


def collect_meetup_data(lat: float = -13.5319, lon: float = -71.9675) -> List[Dict[str, Any]]:
    """Recolecta eventos de Meetup en Cusco."""
    all_events = []
    
    print("\n[4/5] Recolectando eventos de Meetup...")
    try:
        # Eventos generales
        events = get_meetup_events(lat=lat, lon=lon, radius=50, max_results=50)
        all_events.extend(events)
        print(f"  [OK] {len(events)} eventos encontrados")
        
        # Eventos por tema
        topics = ["travel", "tourism", "outdoor"]
        for topic in topics:
            try:
                topic_events = get_meetup_events_by_topic(topic, lat=lat, lon=lon, max_results=10)
                all_events.extend(topic_events)
                print(f"  [OK] {len(topic_events)} eventos de '{topic}' encontrados")
            except Exception as e:
                print(f"  [ERROR] Error obteniendo eventos de '{topic}': {e}")
    except Exception as e:
        print(f"  [ERROR] Error: {e}")
    
    print(f"  Total eventos Meetup: {len(all_events)}")
    return all_events


def collect_eventbrite_data(location: str = "Cusco, Peru") -> List[Dict[str, Any]]:
    """Recolecta eventos de Eventbrite en Cusco."""
    all_events = []
    
    print("\n[5/5] Recolectando eventos de Eventbrite...")
    try:
        events = get_eventbrite_events(location=location, max_results=50)
        all_events.extend(events)
        print(f"  [OK] {len(events)} eventos encontrados")
    except Exception as e:
        print(f"  [ERROR] Error: {e}")
    
    print(f"  Total eventos Eventbrite: {len(all_events)}")
    return all_events


def create_comments_dataframe_pandas(comments: List[Dict[str, Any]]) -> pd.DataFrame:
    """Crea un DataFrame pandas de comentarios y posts."""
    if not comments:
        return pd.DataFrame()
    
    normalized_comments = []
    
    for comment in comments:
        # Extraer texto según la fuente
        text = comment.get('text', '') or comment.get('review_text', '') or comment.get('selftext', '') or comment.get('body', '')
        
        if not text or text == '[deleted]':
            continue
        
        # Normalizar rating y score
        rating = comment.get('rating')
        if rating is not None:
            try:
                rating = float(rating)
            except (ValueError, TypeError):
                rating = None
        
        score = comment.get('score', 0) or comment.get('like_count', 0) or comment.get('upvote_ratio', 0)
        try:
            score = float(score) if score else 0.0
        except (ValueError, TypeError):
            score = 0.0
        
        # Normalizar fecha
        created_at = comment.get('created_at') or comment.get('created_utc') or comment.get('review_date') or comment.get('time_local')
        if created_at:
            if isinstance(created_at, (int, float)):
                try:
                    created_at = datetime.fromtimestamp(created_at).isoformat()
                except:
                    created_at = str(created_at)
            else:
                created_at = str(created_at)
        else:
            created_at = None
        
        # Análisis de sentimiento
        sentiment_result = analyze_sentiment_simple(str(text))
        
        normalized = {
            'comment_id': str(comment.get('comment_id', '') or comment.get('tweet_id', '') or comment.get('id', '') or ''),
            'source': str(comment.get('source', 'unknown')),
            'type': str(comment.get('type', 'comment')),
            'username': str(comment.get('username', '') or comment.get('author_name', '') or ''),
            'text': str(text[:1000]) if text else '',
            'rating': rating,
            'score': score,
            'created_at': created_at,
            'scraped_at': str(comment.get('scraped_at', datetime.now().isoformat())),
            'url': str(comment.get('url', '') or comment.get('permalink', '') or ''),
            'place_name': str(comment.get('place_name', '') or ''),
            'subreddit': str(comment.get('subreddit', '') or ''),
            'sentiment': sentiment_result.get('sentiment', 'neutral'),
            'sentiment_score': sentiment_result.get('sentiment_score', 0.0),
            'sentiment_confidence': sentiment_result.get('confidence', 0.0)
        }
        
        normalized_comments.append(normalized)
    
    df = pd.DataFrame(normalized_comments)
    return df


def create_users_dataframe_pandas(comments: List[Dict[str, Any]]) -> pd.DataFrame:
    """Crea un DataFrame pandas de usuarios a partir de comentarios."""
    if not comments:
        return pd.DataFrame()
    
    users_dict = {}
    
    for comment in comments:
        username = comment.get('username', '') or comment.get('author_name', '')
        source = comment.get('source', 'unknown')
        
        if not username or username == 'Anonymous':
            continue
        
        user_key = f"{source}:{username}"
        
        if user_key not in users_dict:
            users_dict[user_key] = {
                'username': username,
                'source': source,
                'user_id': comment.get('user_id', '') or comment.get('author_id', ''),
                'verified': comment.get('verified', False),
                'total_posts': 0,
                'total_likes': 0,
                'scraped_at': comment.get('scraped_at', datetime.now().isoformat())
            }
        
        # Agregar métricas
        users_dict[user_key]['total_posts'] += 1
        users_dict[user_key]['total_likes'] += comment.get('score', 0) or comment.get('like_count', 0) or comment.get('rating', 0) or 0
    
    users_list = list(users_dict.values())
    df = pd.DataFrame(users_list)
    return df


def create_events_dataframe_pandas(events: List[Dict[str, Any]]) -> pd.DataFrame:
    """Crea un DataFrame pandas de eventos."""
    if not events:
        return pd.DataFrame()
    
    normalized_events = []
    
    for event in events:
        is_free = event.get('is_free', False)
        online_event = event.get('online_event', False)
        
        normalized = {
            'event_id': str(event.get('event_id', '') or ''),
            'source': str(event.get('source', 'unknown')),
            'name': str(event.get('name', '') or ''),
            'description': str(event.get('description', '')[:500] if event.get('description') else ''),
            'url': str(event.get('url', '') or ''),
            'start_time': str(event.get('time_local') or event.get('start_time') or event.get('time') or ''),
            'latitude': event.get('latitude') or event.get('venue_lat'),
            'longitude': event.get('longitude') or event.get('venue_lon'),
            'venue_name': str(event.get('venue_name', '') or ''),
            'venue_city': str(event.get('venue_city', '') or ''),
            'venue_address': str(event.get('venue_address', '') or ''),
            'organizer_name': str(event.get('organizer_name', '') or event.get('group_name', '') or ''),
            'rsvp_count': event.get('yes_rsvp_count', 0) or event.get('rsvp_count', 0) or 0,
            'is_free': str(is_free) if isinstance(is_free, bool) else str(is_free or 'False'),
            'online_event': str(online_event) if isinstance(online_event, bool) else str(online_event or 'False'),
            'scraped_at': str(event.get('scraped_at', datetime.now().isoformat())),
            # Información de Wikipedia
            'wikipedia_title': str(event.get('wikipedia_title', '') or ''),
            'wikipedia_extract': str(event.get('wikipedia_extract', '')[:500] if event.get('wikipedia_extract') else ''),
            'wikipedia_url': str(event.get('wikipedia_url', '') or '')
        }
        
        normalized_events.append(normalized)
    
    df = pd.DataFrame(normalized_events)
    return df


def create_unified_dataset_pandas(
    tripadvisor_reviews: List[Dict[str, Any]],
    reddit_data: List[Dict[str, Any]],
    twitter_data: List[Dict[str, Any]],
    meetup_events: List[Dict[str, Any]],
    eventbrite_events: List[Dict[str, Any]],
    output_path: str = "data/processed/pandas_users_events.parquet"
) -> pd.DataFrame:
    """
    Crea un dataset unificado con todos los datos recolectados usando pandas.
    """
    print("\n" + "=" * 80)
    print("PROCESANDO Y UNIFICANDO DATOS CON PANDAS")
    print("=" * 80)
    
    # 1. Crear DataFrame de comentarios
    print("\n[1/4] Creando DataFrame de comentarios...")
    all_comments = tripadvisor_reviews + reddit_data + twitter_data
    df_comments = create_comments_dataframe_pandas(all_comments)
    print(f"  [OK] {len(df_comments)} comentarios procesados")
    
    # 2. Crear DataFrame de usuarios
    print("\n[2/4] Creando DataFrame de usuarios...")
    df_users = create_users_dataframe_pandas(all_comments)
    print(f"  [OK] {len(df_users)} usuarios únicos identificados")
    
    # 3. Crear DataFrame de eventos
    print("\n[3/4] Creando DataFrame de eventos...")
    all_events = meetup_events + eventbrite_events
    
    # Enriquecer eventos con información de Wikipedia
    print("\n[3.1/4] Enriqueciendo eventos con información de Wikipedia...")
    try:
        wikipedia_descriptions = get_wikipedia_for_cusco_places()
        if wikipedia_descriptions:
            all_events = enrich_events_with_wikipedia(all_events, wikipedia_descriptions)
            print(f"  [OK] Eventos enriquecidos con {len(wikipedia_descriptions)} descripciones de Wikipedia")
    except Exception as e:
        print(f"  [WARN] Error enriqueciendo con Wikipedia (continuando sin Wikipedia): {e}")
    
    df_events = create_events_dataframe_pandas(all_events)
    print(f"  [OK] {len(df_events)} eventos procesados")
    
    # 4. Crear dataset unificado
    print("\n[4/4] Creando dataset unificado...")
    
    # Crear un DataFrame unificado combinando comentarios y eventos
    # Para recomendaciones, necesitamos una matriz usuario-item
    unified_data = []
    
    # Agregar comentarios como interacciones usuario-item
    for _, row in df_comments.iterrows():
        unified_data.append({
            'user_id': row.get('username', ''),
            'item_id': row.get('place_name', '') or row.get('comment_id', ''),
            'rating': row.get('rating') or row.get('score', 0.0) / 5.0 if row.get('score', 0) > 0 else None,
            'source': row.get('source', ''),
            'type': 'comment',
            'text': row.get('text', ''),
            'sentiment': row.get('sentiment', 'neutral'),
            'sentiment_score': row.get('sentiment_score', 0.0),
            'created_at': row.get('created_at', ''),
            'scraped_at': row.get('scraped_at', '')
        })
    
    # Agregar eventos como items
    for _, row in df_events.iterrows():
        unified_data.append({
            'user_id': None,
            'item_id': row.get('event_id', ''),
            'rating': None,
            'source': row.get('source', ''),
            'type': 'event',
            'text': row.get('description', ''),
            'sentiment': None,
            'sentiment_score': None,
            'created_at': row.get('start_time', ''),
            'scraped_at': row.get('scraped_at', ''),
            'event_name': row.get('name', ''),
            'venue_name': row.get('venue_name', ''),
            'venue_city': row.get('venue_city', ''),
            'latitude': row.get('latitude'),
            'longitude': row.get('longitude')
        })
    
    df_unified = pd.DataFrame(unified_data)
    
    # Guardar datasets
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Guardar como CSV (siempre disponible)
    csv_path = output_path.replace('.parquet', '.csv')
    df_unified.to_csv(csv_path, index=False, encoding='utf-8')
    print(f"  [OK] Dataset guardado como CSV: {csv_path}")
    
    # Intentar guardar como parquet si pyarrow está disponible
    try:
        df_unified.to_parquet(output_path, index=False, engine='pyarrow')
        print(f"  [OK] Dataset también guardado como Parquet: {output_path}")
    except ImportError:
        print(f"  [INFO] pyarrow no instalado - solo se guardó CSV")
        print(f"  [INFO] Para instalar: pip install pyarrow")
    except Exception as e:
        print(f"  [WARN] No se pudo guardar Parquet: {e}")
        print(f"  [INFO] Los datos están disponibles en CSV: {csv_path}")
    
    # Guardar DataFrames individuales como CSV
    comments_path = output_path.replace('pandas_users_events', 'pandas_comments').replace('.parquet', '.csv')
    users_path = output_path.replace('pandas_users_events', 'pandas_users').replace('.parquet', '.csv')
    events_path = output_path.replace('pandas_users_events', 'pandas_events').replace('.parquet', '.csv')
    
    df_comments.to_csv(comments_path, index=False, encoding='utf-8')
    df_users.to_csv(users_path, index=False, encoding='utf-8')
    df_events.to_csv(events_path, index=False, encoding='utf-8')
    
    print(f"\n  [OK] DataFrames individuales guardados:")
    print(f"    - Comentarios: {comments_path}")
    print(f"    - Usuarios: {users_path}")
    print(f"    - Eventos: {events_path}")
    
    return df_unified


def main():
    """Función principal para ejecutar el pipeline completo."""
    print("=" * 80)
    print("SISTEMA DE RECOLECCIÓN: USUARIOS, COMENTARIOS Y EVENTOS (PANDAS)")
    print("=" * 80)
    print("\nEsta versión usa pandas en lugar de Spark para evitar problemas de configuración.")
    
    try:
        # TripAdvisor, Meetup y Eventbrite solo devolvían filas simuladas.
        # El dataset queda con Reddit y Twitter.
        print("\nFuentes activas: Reddit y Twitter")
        reddit_data = collect_reddit_data()
        twitter_data = collect_twitter_data()
        tripadvisor_reviews = []
        meetup_events = []
        eventbrite_events = []
        
        # Crear dataset unificado
        df_unified = create_unified_dataset_pandas(
            tripadvisor_reviews=tripadvisor_reviews,
            reddit_data=reddit_data,
            twitter_data=twitter_data,
            meetup_events=meetup_events,
            eventbrite_events=eventbrite_events,
            output_path="data/processed/pandas_users_events.parquet"
        )
        
        print("\n" + "=" * 80)
        print("PIPELINE COMPLETADO EXITOSAMENTE")
        print("=" * 80)
        print(f"\nResumen:")
        print(f"  - Comentarios: {len(df_unified[df_unified['type'] == 'comment'])}")
        print(f"  - Eventos: {len(df_unified[df_unified['type'] == 'event'])}")
        print(f"  - Total registros: {len(df_unified)}")
        print(f"\nArchivos generados:")
        print(f"  - data/processed/pandas_users_events.parquet")
        print(f"  - data/processed/pandas_users_events.csv")
        print("\n¡Listo para usar en el motor de recomendaciones!")
        
    except Exception as e:
        print(f"\n[ERROR] Error en el pipeline: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

