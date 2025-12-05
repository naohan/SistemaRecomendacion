"""
Procesador de Eventos
=====================
Procesa y unifica eventos de múltiples fuentes usando Spark.
"""

from pyspark.sql import SparkSession, DataFrame
from pyspark.sql.functions import col, lit, when, struct, to_timestamp, to_date
from pyspark.sql.types import StructType, StructField, StringType, DoubleType, IntegerType, TimestampType
from typing import List, Dict, Any, Optional
from datetime import datetime


def create_events_dataframe(spark: SparkSession, events: List[Dict[str, Any]]) -> DataFrame:
    """
    Crea un DataFrame Spark a partir de una lista de eventos.
    
    Args:
        spark: Sesión de Spark
        events: Lista de diccionarios con información de eventos
    
    Returns:
        DataFrame con eventos
    """
    # Schema explícito para evitar errores de inferencia
    schema = StructType([
        StructField("event_id", StringType(), True),
        StructField("source", StringType(), True),
        StructField("name", StringType(), True),
        StructField("description", StringType(), True),
        StructField("url", StringType(), True),
        StructField("start_time", StringType(), True),  # Cambiar a StringType
        StructField("latitude", DoubleType(), True),
        StructField("longitude", DoubleType(), True),
        StructField("venue_name", StringType(), True),
        StructField("venue_city", StringType(), True),
        StructField("venue_address", StringType(), True),
        StructField("organizer_name", StringType(), True),
        StructField("rsvp_count", IntegerType(), True),
        StructField("is_free", StringType(), True),  # Cambiar a StringType para evitar problemas
        StructField("online_event", StringType(), True),  # Cambiar a StringType
        StructField("scraped_at", StringType(), True)
    ])
    
    if not events:
        return spark.createDataFrame([], schema)
    
    # Normalizar eventos
    normalized_events = []
    for event in events:
        # Normalizar valores booleanos a strings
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
            'scraped_at': str(event.get('scraped_at', datetime.now().isoformat()))
        }
        
        # Asegurar que todos los campos del schema estén presentes
        for field in schema.fieldNames():
            if field not in normalized:
                normalized[field] = None
        
        normalized_events.append(normalized)
    
    # Asegurar que todos los campos del schema estén presentes
    for event in normalized_events:
        for field in schema.fieldNames():
            if field not in event:
                event[field] = None
    
    # Crear DataFrame con schema explícito (CORREGIDO)
    df = spark.createDataFrame(normalized_events, schema=schema)
    
    # Convertir tipos y limpiar
    df = df \
        .withColumn("latitude", 
                   when(col("latitude").isNull(), None)
                   .otherwise(col("latitude").cast(DoubleType()))) \
        .withColumn("longitude",
                   when(col("longitude").isNull(), None)
                   .otherwise(col("longitude").cast(DoubleType()))) \
        .withColumn("rsvp_count",
                   when(col("rsvp_count").isNull(), 0)
                   .otherwise(col("rsvp_count").cast(IntegerType())))
    
    return df


def create_users_dataframe(spark: SparkSession, comments: List[Dict[str, Any]]) -> DataFrame:
    """
    Crea un DataFrame Spark de usuarios a partir de comentarios y posts.
    
    Args:
        spark: Sesión de Spark
        comments: Lista de diccionarios con comentarios/posts
    
    Returns:
        DataFrame con información de usuarios
    """
    if not comments:
        schema = StructType([
            StructField("username", StringType(), True),
            StructField("source", StringType(), True),
            StructField("user_id", StringType(), True),
            StructField("verified", StringType(), True),
            StructField("total_posts", IntegerType(), True),
            StructField("total_likes", IntegerType(), True),
            StructField("scraped_at", StringType(), True)
        ])
        return spark.createDataFrame([], schema)
    
    # Agregar usuarios por fuente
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
    
    # Crear DataFrame
    df = spark.createDataFrame(users_list)
    
    # Convertir tipos
    df = df \
        .withColumn("verified", col("verified").cast("boolean")) \
        .withColumn("total_posts", col("total_posts").cast(IntegerType())) \
        .withColumn("total_likes", col("total_likes").cast(IntegerType()))
    
    return df


def create_comments_dataframe(spark: SparkSession, comments: List[Dict[str, Any]]) -> DataFrame:
    """
    Crea un DataFrame Spark de comentarios y posts.
    
    Args:
        spark: Sesión de Spark
        comments: Lista de diccionarios con comentarios/posts
    
    Returns:
        DataFrame con comentarios
    """
    # Schema explícito para evitar errores de inferencia
    schema = StructType([
        StructField("comment_id", StringType(), True),
        StructField("source", StringType(), True),
        StructField("type", StringType(), True),
        StructField("username", StringType(), True),
        StructField("text", StringType(), True),
        StructField("rating", DoubleType(), True),
        StructField("score", DoubleType(), True),
        StructField("created_at", StringType(), True),  # StringType para evitar problemas de parsing
        StructField("scraped_at", StringType(), True),
        StructField("url", StringType(), True),
        StructField("place_name", StringType(), True),
        StructField("subreddit", StringType(), True)
    ])
    
    if not comments:
        return spark.createDataFrame([], schema)
    
    # Normalizar comentarios
    normalized_comments = []
    
    for comment in comments:
        # Extraer texto según la fuente
        text = comment.get('text', '') or comment.get('review_text', '') or comment.get('selftext', '') or comment.get('body', '')
        
        if not text or text == '[deleted]':
            continue
        
        # Normalizar rating y score a float para evitar conflictos de tipo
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
        
        # Normalizar y asegurar que todos los campos estén presentes
        created_at = comment.get('created_at') or comment.get('created_utc') or comment.get('review_date') or comment.get('time_local')
        if created_at:
            # Convertir a string si es timestamp
            if isinstance(created_at, (int, float)):
                try:
                    created_at = datetime.fromtimestamp(created_at).isoformat()
                except:
                    created_at = str(created_at)
            else:
                created_at = str(created_at)
        else:
            created_at = None
        
        normalized = {
            'comment_id': str(comment.get('comment_id', '') or comment.get('tweet_id', '') or comment.get('id', '') or ''),
            'source': str(comment.get('source', 'unknown')),
            'type': str(comment.get('type', 'comment')),
            'username': str(comment.get('username', '') or comment.get('author_name', '') or ''),
            'text': str(text[:1000]) if text else '',  # Limitar longitud
            'rating': rating,  # Ya convertido a float o None
            'score': score,  # Ya convertido a float
            'created_at': created_at,  # Ya convertido a string o None
            'scraped_at': str(comment.get('scraped_at', datetime.now().isoformat())),
            'url': str(comment.get('url', '') or comment.get('permalink', '') or ''),
            'place_name': str(comment.get('place_name', '') or ''),
            'subreddit': str(comment.get('subreddit', '') or '')
        }
        
        # Asegurar que todos los campos del schema estén presentes
        for field in schema.fieldNames():
            if field not in normalized:
                normalized[field] = None
        normalized_comments.append(normalized)
    
    # Crear DataFrame con schema explícito (CORREGIDO)
    df = spark.createDataFrame(normalized_comments, schema=schema)
    
    # Convertir tipos - asegurar consistencia
    from pyspark.sql.functions import when
    
    df = df \
        .withColumn("rating", 
                   when(col("rating").isNull(), None)
                   .otherwise(col("rating").cast(DoubleType()))) \
        .withColumn("score", 
                   when(col("score").isNull(), 0.0)
                   .otherwise(col("score").cast(DoubleType())))
    
    # Procesar fechas
    try:
        df = df.withColumn("created_at", to_timestamp(col("created_at"), "yyyy-MM-dd'T'HH:mm:ss"))
    except:
        try:
            df = df.withColumn("created_at", to_date(col("created_at"), "yyyy-MM-dd"))
        except:
            df = df.withColumn("created_at", lit(None).cast(TimestampType()))
    
    return df

