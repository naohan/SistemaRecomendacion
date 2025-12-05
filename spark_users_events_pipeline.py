"""
Pipeline Principal: Usuarios, Comentarios y Eventos
====================================================
Sistema de recolección y procesamiento de datos de usuarios, comentarios
y eventos desde múltiples fuentes usando Apache Spark.

Fuentes:
- TripAdvisor (scraping)
- Reddit API
- Twitter/X API
- Meetup Open Events API
- Eventbrite API
- Datos del Estado: IGP, INAIGEM
"""

import os
import sys
from typing import List, Dict, Any, Optional
from datetime import datetime

# Configurar encoding UTF-8 para Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except:
        pass  # Si no se puede reconfigurar, continuar

# Cargar tokens desde .env si existe
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv es opcional

# Agregar módulos al path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from pyspark.sql import SparkSession, DataFrame
from pyspark.sql.functions import col, lit, when, round as spark_round, struct, array

# Importar scrapers
from modules.scrapers.tripadvisor_scraper import scrape_tripadvisor, scrape_tripadvisor_search
from modules.scrapers.reddit_scraper import get_reddit_comments, get_reddit_hot_posts
from modules.scrapers.twitter_scraper import get_twitter_posts
from modules.scrapers.meetup_scraper import get_meetup_events, get_meetup_events_by_topic
from modules.scrapers.eventbrite_scraper import get_eventbrite_events

# Importar procesadores
from modules.events.event_processor import (
    create_events_dataframe,
    create_users_dataframe,
    create_comments_dataframe
)

# Importar análisis de sentimientos
from modules.sentiment.sentiment_analyzer import add_sentiment_to_dataframe

# Importar datos del Estado
from modules.state_data.state_data_loader import (
    load_igp_events_spark,
    load_inaigem_climate_spark
)

# Importar configuración de Spark
from spark_data_pipeline import create_spark_session


def collect_tripadvisor_data(queries: List[str] = None) -> List[Dict[str, Any]]:
    """
    Recolecta datos de TripAdvisor.
    
    Args:
        queries: Lista de términos de búsqueda
    
    Returns:
        Lista de reseñas de TripAdvisor
    """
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
    """
    Recolecta datos de Reddit enfocados en Cusco/Machu Picchu.
    
    Args:
        queries: Lista de términos de búsqueda
    
    Returns:
        Lista de posts y comentarios de Reddit
    """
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
    """
    Recolecta datos de Twitter/X enfocados en Cusco/Machu Picchu.
    
    Args:
        queries: Lista de términos de búsqueda
    
    Returns:
        Lista de tweets
    """
    if queries is None:
        queries = ["#MachuPicchu", "#Cusco", "Machu Picchu", "Cusco travel", "Sacred Valley Peru"]
    
    all_tweets = []
    
    # Verificar tokens
    bearer_token = os.getenv("TWITTER_BEARER_TOKEN")
    api_key = os.getenv("TWITTER_API_KEY")
    
    if not bearer_token and not api_key:
        print("\n[3/5] Recolectando datos de Twitter...")
        print("  [WARN] TWITTER_BEARER_TOKEN o TWITTER_API_KEY no configurados")
        print("  Omitiendo recolección de Twitter")
        return all_tweets
    
    print("\n[3/5] Recolectando datos de Twitter...")
    for query in queries:
        print(f"  Buscando: {query}")
        try:
            tweets = get_twitter_posts(query, max_results=50)
            all_tweets.extend(tweets)
            print(f"    [OK] {len(tweets)} tweets encontrados")
        except Exception as e:
            print(f"    [ERROR] Error: {e}")
    
    print(f"  Total tweets: {len(all_tweets)}")
    return all_tweets


def collect_meetup_data(lat: float = -13.5319, lon: float = -71.9675) -> List[Dict[str, Any]]:
    """
    Recolecta eventos de Meetup en Cusco.
    
    Args:
        lat: Latitud (default: Cusco)
        lon: Longitud (default: Cusco)
    
    Returns:
        Lista de eventos de Meetup
    """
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
    """
    Recolecta eventos de Eventbrite en Cusco.
    
    Args:
        location: Ubicación para buscar eventos (default: Cusco)
    
    Returns:
        Lista de eventos de Eventbrite
    """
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


def create_unified_dataset(
    spark: SparkSession,
    tripadvisor_reviews: List[Dict[str, Any]],
    reddit_data: List[Dict[str, Any]],
    twitter_data: List[Dict[str, Any]],
    meetup_events: List[Dict[str, Any]],
    eventbrite_events: List[Dict[str, Any]],
    igp_path: Optional[str] = None,
    inaigem_path: Optional[str] = None,
    output_path: str = "data/processed/spark_users_events.parquet"
) -> DataFrame:
    """
    Crea un dataset unificado con todos los datos recolectados.
    
    Args:
        spark: Sesión de Spark
        tripadvisor_reviews: Reseñas de TripAdvisor
        reddit_data: Datos de Reddit
        twitter_data: Tweets de Twitter
        meetup_events: Eventos de Meetup
        eventbrite_events: Eventos de Eventbrite
        igp_path: Ruta al dataset IGP (opcional)
        inaigem_path: Ruta al dataset INAIGEM (opcional)
        output_path: Ruta donde guardar el dataset final
    
    Returns:
        DataFrame Spark unificado
    """
    print("\n" + "=" * 80)
    print("PROCESANDO Y UNIFICANDO DATOS CON SPARK")
    print("=" * 80)
    
    # 1. Crear DataFrames de comentarios
    print("\n[1/6] Creando DataFrame de comentarios...")
    all_comments = tripadvisor_reviews + reddit_data + twitter_data
    df_comments = create_comments_dataframe(spark, all_comments)
    # Evitar count() que requiere workers - usar try/except
    try:
        comment_count = df_comments.count()
        print(f"  [OK] {comment_count} comentarios procesados")
    except Exception as e:
        print(f"  [WARN] Error contando comentarios (continuando): {e}")
        print(f"  [OK] DataFrame de comentarios creado (schema: {len(df_comments.columns)} columnas)")
    
    # 2. Agregar análisis de sentimientos
    print("\n[2/6] Analizando sentimientos...")
    df_comments = add_sentiment_to_dataframe(df_comments, text_column='text')
    print(f"  [OK] Sentimientos analizados")
    
    # 3. Crear DataFrame de usuarios
    print("\n[3/6] Creando DataFrame de usuarios...")
    df_users = create_users_dataframe(spark, all_comments)
    try:
        user_count = df_users.count()
        print(f"  [OK] {user_count} usuarios únicos identificados")
    except Exception as e:
        print(f"  [WARN] Error contando usuarios (continuando): {e}")
        print(f"  [OK] DataFrame de usuarios creado (schema: {len(df_users.columns)} columnas)")
    
    # 4. Crear DataFrame de eventos
    print("\n[4/6] Creando DataFrame de eventos...")
    all_events = meetup_events + eventbrite_events
    df_events = create_events_dataframe(spark, all_events)
    try:
        event_count = df_events.count()
        print(f"  [OK] {event_count} eventos procesados")
    except Exception as e:
        print(f"  [WARN] Error contando eventos (continuando): {e}")
        print(f"  [OK] DataFrame de eventos creado (schema: {len(df_events.columns)} columnas)")
    
    # 5. Cargar datos del Estado
    print("\n[5/6] Cargando datos del Estado...")
    
    df_igp = None
    if igp_path and os.path.exists(igp_path):
        try:
            df_igp = load_igp_events_spark(spark, igp_path)
            try:
                igp_count = df_igp.count()
                print(f"  [OK] {igp_count} eventos IGP cargados")
            except Exception as e:
                print(f"  [WARN] Error contando IGP (continuando): {e}")
                print(f"  [OK] DataFrame IGP cargado (schema: {len(df_igp.columns)} columnas)")
        except Exception as e:
            print(f"  [ERROR] Error cargando IGP: {e}")
    
    df_inaigem = None
    if inaigem_path and os.path.exists(inaigem_path):
        try:
            df_inaigem = load_inaigem_climate_spark(spark, inaigem_path)
            try:
                inaigem_count = df_inaigem.count()
                print(f"  [OK] {inaigem_count} datos INAIGEM cargados")
            except Exception as e:
                print(f"  [WARN] Error contando INAIGEM (continuando): {e}")
                print(f"  [OK] DataFrame INAIGEM cargado (schema: {len(df_inaigem.columns)} columnas)")
        except Exception as e:
            print(f"  [ERROR] Error cargando INAIGEM: {e}")
    
    # 6. Unificar todo en un DataFrame principal
    print("\n[6/6] Unificando dataset final...")
    
    # Crear DataFrame principal con comentarios como base
    df_unified = df_comments.select(
        col("comment_id").alias("id"),
        col("source"),
        col("type"),
        col("username"),
        col("text"),
        col("rating"),
        col("score"),
        col("sentiment"),
        col("sentiment_score"),
        col("sentiment_confidence"),
        col("created_at"),
        lit(None).cast("double").alias("latitude"),
        lit(None).cast("double").alias("longitude"),
        lit("comment").alias("record_type"),
        col("scraped_at")
    )
    
    # Agregar eventos (si tienen coordenadas, pueden unirse por ubicación)
    try:
        events_count = df_events.count()
        has_events = events_count > 0
    except:
        has_events = True  # Asumir que hay eventos si no podemos contar
    
    if has_events:
        df_events_selected = df_events.select(
            col("event_id").alias("id"),
            col("source"),
            lit("event").alias("type"),
            col("organizer_name").alias("username"),
            col("description").alias("text"),
            lit(None).cast("double").alias("rating"),
            col("rsvp_count").alias("score"),
            lit(None).cast("string").alias("sentiment"),
            lit(None).cast("double").alias("sentiment_score"),
            lit(None).cast("double").alias("sentiment_confidence"),
            col("start_time").alias("created_at"),
            col("latitude"),
            col("longitude"),
            lit("event").alias("record_type"),
            col("scraped_at")
        )
        
        df_unified = df_unified.unionByName(df_events_selected, allowMissingColumns=True)
    
    # Agregar eventos IGP (sísmicos)
    try:
        igp_count = df_igp.count() if df_igp is not None else 0
        has_igp = igp_count > 0
    except:
        has_igp = df_igp is not None
    
    if has_igp:
        df_igp_selected = df_igp.select(
            lit(None).cast("string").alias("id"),
            col("data_source").alias("source"),
            col("event_type").alias("type"),
            lit("IGP").alias("username"),
            lit("Seismic event").alias("text"),
            lit(None).cast("double").alias("rating"),
            lit(0).cast("int").alias("score"),
            lit("neutral").cast("string").alias("sentiment"),
            lit(0.0).cast("double").alias("sentiment_score"),
            lit(0.0).cast("double").alias("sentiment_confidence"),
            col("event_date").alias("created_at"),
            col("latitude"),
            col("longitude"),
            lit("seismic_event").alias("record_type"),
            col("loaded_at").alias("scraped_at")
        )
        
        df_unified = df_unified.unionByName(df_igp_selected, allowMissingColumns=True)
    
    # Agregar datos INAIGEM (climáticos)
    try:
        inaigem_count = df_inaigem.count() if df_inaigem is not None else 0
        has_inaigem = inaigem_count > 0
    except:
        has_inaigem = df_inaigem is not None
    
    if has_inaigem:
        df_inaigem_selected = df_inaigem.select(
            lit(None).cast("string").alias("id"),
            col("data_source").alias("source"),
            col("data_type").alias("type"),
            lit("INAIGEM").alias("username"),
            lit("Climate data").alias("text"),
            lit(None).cast("double").alias("rating"),
            lit(0).cast("int").alias("score"),
            lit("neutral").cast("string").alias("sentiment"),
            lit(0.0).cast("double").alias("sentiment_score"),
            lit(0.0).cast("double").alias("sentiment_confidence"),
            col("measurement_date").alias("created_at"),
            col("latitude"),
            col("longitude"),
            lit("climate_data").alias("record_type"),
            col("loaded_at").alias("scraped_at")
        )
        
        df_unified = df_unified.unionByName(df_inaigem_selected, allowMissingColumns=True)
    
    # Agregar columnas de coordenadas redondeadas para joins
    df_unified = df_unified \
        .withColumn("lat_rounded", 
                   when(col("latitude").isNotNull(), 
                        spark_round(col("latitude"), 4))
                   .otherwise(None)) \
        .withColumn("lon_rounded",
                   when(col("longitude").isNotNull(),
                        spark_round(col("longitude"), 4))
                   .otherwise(None))
    
    # Guardar dataset unificado
    print(f"\nGuardando dataset unificado en {output_path}...")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    df_unified.write \
        .mode("overwrite") \
        .option("compression", "snappy") \
        .parquet(output_path)
    
    print(f"\n[OK] Dataset unificado creado exitosamente!")
    try:
        unified_count = df_unified.count()
        print(f"  Total de registros: {unified_count}")
    except Exception as e:
        print(f"  [WARN] Error contando registros (continuando): {e}")
        print(f"  [OK] Dataset unificado creado (schema: {len(df_unified.columns)} columnas)")
    print(f"  Ubicación: {output_path}")
    
    # Mostrar estadísticas (protegidas)
    print("\n" + "-" * 80)
    print("ESTADÍSTICAS DEL DATASET")
    print("-" * 80)
    try:
        print("\nPor fuente de datos:")
        df_unified.groupBy("source").count().orderBy(col("count").desc()).show(truncate=False)
    except Exception as e:
        print(f"  [WARN] Error mostrando estadísticas por fuente: {e}")
    
    try:
        print("\nPor tipo de registro:")
        df_unified.groupBy("record_type").count().orderBy(col("count").desc()).show(truncate=False)
    except Exception as e:
        print(f"  [WARN] Error mostrando estadísticas por tipo: {e}")
    
    try:
        print("\nPor sentimiento:")
        df_unified.filter(col("sentiment").isNotNull()).groupBy("sentiment").count().orderBy(col("count").desc()).show(truncate=False)
    except Exception as e:
        print(f"  [WARN] Error mostrando estadísticas por sentimiento: {e}")
    
    return df_unified


def main():
    """Función principal para ejecutar el pipeline completo."""
    # Configurar encoding UTF-8 para Windows
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding='utf-8')
            sys.stderr.reconfigure(encoding='utf-8')
        except:
            pass
    
    print("=" * 80)
    print("SISTEMA DE RECOLECCIÓN: USUARIOS, COMENTARIOS Y EVENTOS")
    print("=" * 80)
    
    # Configurar Python para Spark workers (Windows)
    python_exe = sys.executable  # Python del venv actual
    os.environ['PYSPARK_PYTHON'] = python_exe
    os.environ['PYSPARK_DRIVER_PYTHON'] = python_exe
    
    # Crear sesión Spark
    spark = create_spark_session("UsersEventsPipeline")
    
    try:
        # Recolectar datos de todas las fuentes
        tripadvisor_reviews = collect_tripadvisor_data()
        reddit_data = collect_reddit_data()
        twitter_data = collect_twitter_data()
        meetup_events = collect_meetup_data()
        eventbrite_events = collect_eventbrite_data()
        
        # Configurar rutas a datasets del Estado
        igp_path = os.getenv("IGP_PATH", "IGP_CatalogoEventosSismicosVolcanMisti_2024_Dataset_0.csv")
        inaigem_path = os.getenv("INAIGEM_PATH", "2 Dataset INAIGEM Palcacocha_PNDA_0.csv")
        
        # Crear dataset unificado
        df_unified = create_unified_dataset(
            spark=spark,
            tripadvisor_reviews=tripadvisor_reviews,
            reddit_data=reddit_data,
            twitter_data=twitter_data,
            meetup_events=meetup_events,
            eventbrite_events=eventbrite_events,
            igp_path=igp_path,
            inaigem_path=inaigem_path,
            output_path="data/processed/spark_users_events.parquet"
        )
        
        print("\n" + "=" * 80)
        print("PIPELINE COMPLETADO EXITOSAMENTE")
        print("=" * 80)
        
    except Exception as e:
        print(f"\n[ERROR] Error en el pipeline: {e}")
        import traceback
        traceback.print_exc()
    finally:
        spark.stop()


if __name__ == "__main__":
    main()

