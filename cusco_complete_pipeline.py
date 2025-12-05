"""
Pipeline Completo para Cusco - Machu Picchu
===========================================
Sistema integrado que combina APIs funcionales con fallbacks
para generar un dataset completo de recomendación turística.
"""

import os
import sys
import json
import time
from typing import List, Dict, Any, Optional
from datetime import datetime

# Agregar módulos al path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Cargar tokens desde .env
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from pyspark.sql import SparkSession, DataFrame
from pyspark.sql.functions import col, lit, when, avg, count, struct, array
from pyspark.sql.types import StructType, StructField, StringType, DoubleType, IntegerType, TimestampType

# Importar funciones
from spark_data_pipeline import create_spark_session, get_weather, get_overpass_places, get_wikipedia_description, load_geonames_spark
from modules.scrapers.reddit_scraper import get_reddit_comments
from modules.scrapers.twitter_scraper import get_twitter_posts
from modules.events.event_processor import create_comments_dataframe, create_events_dataframe, create_users_dataframe
from modules.sentiment.sentiment_analyzer import add_sentiment_to_dataframe
from modules.state_data.state_data_loader import load_igp_events_spark, load_inaigem_climate_spark

# Coordenadas de Cusco y Machu Picchu
CUSCO_LAT = -13.5319
CUSCO_LON = -71.9675
MACHU_PICCHU_LAT = -13.1631
MACHU_PICCHU_LON = -72.5450
SACRED_VALLEY_LAT = -13.3081
SACRED_VALLEY_LON = -72.1167


def get_cusco_weather_data() -> Dict[str, Any]:
    """Obtiene datos del clima en Machu Picchu usando API 2.5 (plan free)."""
    print("\n[CLIMA] Obteniendo datos de OpenWeather para Machu Picchu...")
    try:
        weather = get_weather(MACHU_PICCHU_LAT, MACHU_PICCHU_LON)
        if weather:
            print(f"  ✓ Temperatura: {weather.get('temperature')}°C")
            print(f"  ✓ Condiciones: {weather.get('weather_description')}")
        else:
            print("  ⚠ No se pudieron obtener datos del clima")
        return weather or {}
    except Exception as e:
        print(f"  ⚠ Error obteniendo clima: {e}")
        return {}


def get_cusco_osm_places() -> List[Dict[str, Any]]:
    """Obtiene lugares turísticos de Cusco desde OpenStreetMap."""
    print("\n[OSM] Obteniendo lugares turísticos de Cusco desde Overpass...")
    all_places = []
    
    # Buscar en Machu Picchu
    try:
        places_mp = get_overpass_places(MACHU_PICCHU_LAT, MACHU_PICCHU_LON, radius=50000)
        all_places.extend(places_mp)
        print(f"  ✓ {len(places_mp)} lugares encontrados en Machu Picchu")
    except Exception as e:
        print(f"  ⚠ Error en Machu Picchu: {e}")
    
    # Buscar en Cusco
    try:
        places_cusco = get_overpass_places(CUSCO_LAT, CUSCO_LON, radius=50000)
        all_places.extend(places_cusco)
        print(f"  ✓ {len(places_cusco)} lugares encontrados en Cusco")
    except Exception as e:
        print(f"  ⚠ Error en Cusco: {e}")
    
    # Filtrar lugares relevantes
    tourism_keywords = ['viewpoint', 'archaeological_site', 'attraction', 'museum', 
                       'ruins', 'monument', 'temple', 'fortress']
    
    filtered = []
    seen_ids = set()
    
    for place in all_places:
        place_id = place.get('osm_id')
        if place_id and place_id in seen_ids:
            continue
        seen_ids.add(place_id)
        
        category = place.get('category', '').lower()
        tourism = place.get('tourism', '').lower()
        name = place.get('name', '').lower()
        
        is_relevant = (
            any(kw in category for kw in tourism_keywords) or
            any(kw in tourism for kw in tourism_keywords) or
            any(kw in name for kw in ['machu', 'picchu', 'cusco', 'cusco', 'sacred', 'valley', 
                                     'sagrado', 'ollantaytambo', 'aguas calientes', 'sacsayhuaman'])
        )
        
        if is_relevant:
            place['region'] = 'cusco_machupicchu'
            filtered.append(place)
    
    print(f"  ✓ Total lugares turísticos relevantes: {len(filtered)}")
    return filtered


def get_cusco_wikipedia_descriptions() -> List[Dict[str, Any]]:
    """Obtiene descripciones de Wikipedia para lugares clave."""
    print("\n[WIKIPEDIA] Obteniendo descripciones de lugares clave...")
    
    places = [
        ("Machu Picchu", MACHU_PICCHU_LAT, MACHU_PICCHU_LON),
        ("Cusco", CUSCO_LAT, CUSCO_LON),
        ("Ollantaytambo", SACRED_VALLEY_LAT, SACRED_VALLEY_LON),
        ("Valle Sagrado de los Incas", SACRED_VALLEY_LAT, SACRED_VALLEY_LON),
        ("Sacsayhuamán", CUSCO_LAT, CUSCO_LON),
        ("Aguas Calientes", MACHU_PICCHU_LAT, MACHU_PICCHU_LON),
    ]
    
    descriptions = []
    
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
    
    return descriptions


def get_cusco_reddit_data() -> List[Dict[str, Any]]:
    """Recolecta datos de Reddit sobre Cusco/Machu Picchu."""
    print("\n[REDDIT] Recolectando datos de Reddit...")
    print("  Nota: Reddit tiene rate limits estrictos, puede tomar tiempo...")
    
    queries = [
        "Machu Picchu",
        "Cusco travel",
        "Sacred Valley",
        "Cusco Peru"
    ]
    
    all_data = []
    
    for query in queries:
        try:
            # Limitar a 10 resultados por query para evitar rate limits
            comments = get_reddit_comments(query, subreddit="travel", limit=10)
            all_data.extend(comments)
            print(f"  ✓ '{query}': {len(comments)} posts/comentarios")
            # Rate limiting más largo para evitar 429
            time.sleep(3)
        except Exception as e:
            error_msg = str(e)
            if "429" in error_msg or "Too Many Requests" in error_msg:
                print(f"  ⚠ Rate limit alcanzado para '{query}' - esperando...")
                time.sleep(10)  # Esperar más tiempo si hay rate limit
            else:
                print(f"  ⚠ Error en '{query}': {e}")
            continue
    
    print(f"  ✓ Total datos Reddit: {len(all_data)}")
    return all_data


def get_cusco_twitter_data() -> List[Dict[str, Any]]:
    """Recolecta tweets sobre Cusco/Machu Picchu."""
    print("\n[TWITTER] Recolectando tweets...")
    
    # Verificar tokens
    bearer_token = os.getenv("TWITTER_BEARER_TOKEN")
    access_token = os.getenv("TWITTER_ACCESS_TOKEN")
    
    if not bearer_token and not access_token:
        print("  ⚠ Tokens de Twitter no configurados")
        print("  Omitiendo recolección de Twitter")
        return []
    
    queries = [
        "#MachuPicchu",
        "#Cusco",
        "Machu Picchu",
        "Cusco travel"
    ]
    
    all_tweets = []
    
    for query in queries:
        try:
            tweets = get_twitter_posts(query, max_results=25)
            all_tweets.extend(tweets)
            print(f"  ✓ '{query}': {len(tweets)} tweets")
            time.sleep(3)  # Rate limiting estricto
        except Exception as e:
            print(f"  ⚠ Error en '{query}': {e}")
            continue
    
    print(f"  ✓ Total tweets: {len(all_tweets)}")
    return all_tweets


def create_fallback_events() -> List[Dict[str, Any]]:
    """Crea eventos de fallback cuando las APIs fallan."""
    print("\n[FALLBACK] Creando eventos turísticos de Cusco (fallback)...")
    
    events = [
        {
            'source': 'fallback',
            'event_id': 'cusco_001',
            'name': 'Visita a Machu Picchu',
            'description': 'La ciudadela inca más famosa del mundo, Patrimonio de la Humanidad',
            'latitude': MACHU_PICCHU_LAT,
            'longitude': MACHU_PICCHU_LON,
            'venue_name': 'Machu Picchu',
            'venue_city': 'Aguas Calientes',
            'start_time': datetime.now().isoformat(),
            'is_free': False,
            'online_event': False,
            'scraped_at': datetime.now().isoformat()
        },
        {
            'source': 'fallback',
            'event_id': 'cusco_002',
            'name': 'Tour por el Valle Sagrado',
            'description': 'Recorrido por Ollantaytambo, Pisac y Chinchero',
            'latitude': SACRED_VALLEY_LAT,
            'longitude': SACRED_VALLEY_LON,
            'venue_name': 'Valle Sagrado',
            'venue_city': 'Urubamba',
            'start_time': datetime.now().isoformat(),
            'is_free': False,
            'online_event': False,
            'scraped_at': datetime.now().isoformat()
        },
        {
            'source': 'fallback',
            'event_id': 'cusco_003',
            'name': 'Visita a Sacsayhuamán',
            'description': 'Fortaleza inca con impresionantes muros de piedra',
            'latitude': CUSCO_LAT,
            'longitude': CUSCO_LON,
            'venue_name': 'Sacsayhuamán',
            'venue_city': 'Cusco',
            'start_time': datetime.now().isoformat(),
            'is_free': False,
            'online_event': False,
            'scraped_at': datetime.now().isoformat()
        },
        {
            'source': 'fallback',
            'event_id': 'cusco_004',
            'name': 'Museo de Arte Precolombino',
            'description': 'Museo con arte precolombino en el centro de Cusco',
            'latitude': CUSCO_LAT,
            'longitude': CUSCO_LON,
            'venue_name': 'Museo de Arte Precolombino',
            'venue_city': 'Cusco',
            'start_time': datetime.now().isoformat(),
            'is_free': False,
            'online_event': False,
            'scraped_at': datetime.now().isoformat()
        },
        {
            'source': 'fallback',
            'event_id': 'cusco_005',
            'name': 'Trekking a Huayna Picchu',
            'description': 'Caminata desafiante a la montaña detrás de Machu Picchu',
            'latitude': MACHU_PICCHU_LAT,
            'longitude': MACHU_PICCHU_LON,
            'venue_name': 'Huayna Picchu',
            'venue_city': 'Machu Picchu',
            'start_time': datetime.now().isoformat(),
            'is_free': False,
            'online_event': False,
            'scraped_at': datetime.now().isoformat()
        },
        {
            'source': 'fallback',
            'event_id': 'cusco_006',
            'name': 'Mercado de San Pedro',
            'description': 'Mercado tradicional con comida local y artesanías',
            'latitude': CUSCO_LAT,
            'longitude': CUSCO_LON,
            'venue_name': 'Mercado de San Pedro',
            'venue_city': 'Cusco',
            'start_time': datetime.now().isoformat(),
            'is_free': True,
            'online_event': False,
            'scraped_at': datetime.now().isoformat()
        },
        {
            'source': 'fallback',
            'event_id': 'cusco_007',
            'name': 'Qorikancha - Templo del Sol',
            'description': 'Templo inca más importante, ahora convento de Santo Domingo',
            'latitude': CUSCO_LAT,
            'longitude': CUSCO_LON,
            'venue_name': 'Qorikancha',
            'venue_city': 'Cusco',
            'start_time': datetime.now().isoformat(),
            'is_free': False,
            'online_event': False,
            'scraped_at': datetime.now().isoformat()
        },
        {
            'source': 'fallback',
            'event_id': 'cusco_008',
            'name': 'Mirador de San Cristóbal',
            'description': 'Vista panorámica de toda la ciudad de Cusco',
            'latitude': CUSCO_LAT,
            'longitude': CUSCO_LON,
            'venue_name': 'Mirador de San Cristóbal',
            'venue_city': 'Cusco',
            'start_time': datetime.now().isoformat(),
            'is_free': True,
            'online_event': False,
            'scraped_at': datetime.now().isoformat()
        },
        {
            'source': 'fallback',
            'event_id': 'cusco_009',
            'name': 'Baños Termales de Aguas Calientes',
            'description': 'Aguas termales relajantes después de visitar Machu Picchu',
            'latitude': MACHU_PICCHU_LAT,
            'longitude': MACHU_PICCHU_LON,
            'venue_name': 'Baños Termales',
            'venue_city': 'Aguas Calientes',
            'start_time': datetime.now().isoformat(),
            'is_free': False,
            'online_event': False,
            'scraped_at': datetime.now().isoformat()
        }
    ]
    
    print(f"  ✓ {len(events)} eventos creados")
    return events


def load_geonames_cusco_region(spark: SparkSession) -> DataFrame:
    """Carga GeoNames filtrado por región de Cusco."""
    print("\n[GEONAMES] Cargando lugares de Cusco desde PE.txt...")
    
    # Cargar todos los GeoNames
    df_all = load_geonames_spark(spark, "PE.txt")
    
    # Filtrar por región de Cusco - CORREGIDO: usar & en lugar de and_()
    df_cusco = df_all.filter(
        (col("latitude") >= -14.5) &
        (col("latitude") <= -12.5) &
        (col("longitude") >= -73.0) &
        (col("longitude") <= -71.0)
    )
    
    # Filtrar por nombres relevantes
    from pyspark.sql.functions import lower
    
    cusco_keywords = ['cusco', 'cusco', 'machu', 'picchu', 'ollantaytambo', 
                      'aguas calientes', 'urubamba', 'pisac', 'chinchero',
                      'sagrado', 'sacred', 'valley', 'valle', 'sacsayhuaman']
    
    name_filter = None
    for keyword in cusco_keywords:
        condition = lower(col("name")).contains(keyword) | \
                   lower(col("asciiname")).contains(keyword)
        if name_filter is None:
            name_filter = condition
        else:
            name_filter = name_filter | condition
    
    # CORREGIDO: usar is not None en lugar de evaluación booleana
    if name_filter is not None:
        df_cusco = df_cusco.filter(name_filter)
    
    count = df_cusco.count()
    print(f"  ✓ {count} lugares de Cusco encontrados")
    
    return df_cusco


def create_unified_cusco_dataset(
    spark: SparkSession,
    reddit_data: List[Dict[str, Any]],
    twitter_data: List[Dict[str, Any]],
    osm_places: List[Dict[str, Any]],
    wikipedia_descriptions: List[Dict[str, Any]],
    weather_data: Dict[str, Any],
    fallback_events: List[Dict[str, Any]],
    geonames_df: Optional[DataFrame] = None,
    igp_path: Optional[str] = None,
    inaigem_path: Optional[str] = None,
    output_path: str = "data/final/cusco_machupicchu_dataset.parquet"
) -> DataFrame:
    """Crea dataset unificado para Cusco-Machu Picchu."""
    
    print("\n" + "=" * 80)
    print("CREANDO DATASET UNIFICADO CUSCO - MACHU PICCHU")
    print("=" * 80)
    
    # 1. Crear DataFrame de comentarios
    print("\n[1/6] Procesando comentarios...")
    all_comments = reddit_data + twitter_data
    df_comments = create_comments_dataframe(spark, all_comments)
    print(f"  ✓ {df_comments.count()} comentarios procesados")
    
    # 2. Agregar análisis de sentimientos
    print("\n[2/6] Analizando sentimientos...")
    df_comments = add_sentiment_to_dataframe(df_comments, text_column='text')
    print(f"  ✓ Sentimientos analizados")
    
    # 3. Crear DataFrame de usuarios
    print("\n[3/6] Procesando usuarios...")
    df_users = create_users_dataframe(spark, all_comments)
    print(f"  ✓ {df_users.count()} usuarios identificados")
    
    # 4. Crear DataFrame de eventos (combinar OSM + fallback)
    print("\n[4/6] Procesando eventos...")
    
    # Convertir lugares OSM a formato de eventos
    osm_events = []
    for place in osm_places:
        osm_events.append({
            'source': 'osm',
            'event_id': f"osm_{place.get('osm_id', '')}",
            'name': place.get('name', 'Lugar turístico'),
            'description': place.get('description', ''),
            'latitude': place.get('latitude'),
            'longitude': place.get('longitude'),
            'venue_name': place.get('name', ''),
            'venue_city': 'Cusco',
            'start_time': datetime.now().isoformat(),
            'is_free': True,
            'online_event': False,
            'scraped_at': datetime.now().isoformat()
        })
    
    all_events = fallback_events + osm_events
    
    # Enriquecer eventos con descripciones de Wikipedia
    wiki_dict = {w.get('place_name', ''): w for w in wikipedia_descriptions}
    for event in all_events:
        event_name = event.get('name', '')
        for wiki_name, wiki_data in wiki_dict.items():
            if wiki_name.lower() in event_name.lower() or event_name.lower() in wiki_name.lower():
                event['wikipedia_extract'] = wiki_data.get('extract', '')
                break
    
    df_events = create_events_dataframe(spark, all_events)
    print(f"  ✓ {df_events.count()} eventos procesados")
    
    # 5. Cargar datos del Estado
    print("\n[5/6] Cargando datos del Estado...")
    
    df_igp = None
    if igp_path and os.path.exists(igp_path):
        try:
            df_igp = load_igp_events_spark(spark, igp_path)
            print(f"  ✓ {df_igp.count()} eventos IGP")
        except Exception as e:
            print(f"  ⚠ Error IGP: {e}")
    
    df_inaigem = None
    if inaigem_path and os.path.exists(inaigem_path):
        try:
            df_inaigem = load_inaigem_climate_spark(spark, inaigem_path)
            print(f"  ✓ {df_inaigem.count()} datos INAIGEM")
        except Exception as e:
            print(f"  ⚠ Error INAIGEM: {e}")
    
    # 6. Unificar todo
    print("\n[6/6] Unificando dataset final...")
    
    # Base: comentarios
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
    
    # Agregar eventos
    if df_events.count() > 0:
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
    
    # Agregar datos IGP
    if df_igp is not None and df_igp.count() > 0:
        df_igp_selected = df_igp.select(
            lit(None).cast("string").alias("id"),
            col("data_source").alias("source"),
            col("event_type").alias("type"),
            lit("IGP").alias("username"),
            lit("Seismic event").alias("text"),
            lit(None).cast("double").alias("rating"),
            lit(0).cast("double").alias("score"),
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
    
    # Agregar datos INAIGEM
    if df_inaigem is not None and df_inaigem.count() > 0:
        df_inaigem_selected = df_inaigem.select(
            lit(None).cast("string").alias("id"),
            col("data_source").alias("source"),
            col("data_type").alias("type"),
            lit("INAIGEM").alias("username"),
            lit("Climate data").alias("text"),
            lit(None).cast("double").alias("rating"),
            lit(0).cast("double").alias("score"),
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
    
    # Agregar datos del clima
    if weather_data:
        weather_row = {
            'id': 'weather_machupicchu',
            'source': 'openweather',
            'type': 'weather',
            'username': 'OpenWeather',
            'text': json.dumps(weather_data),
            'rating': None,
            'score': 0.0,
            'sentiment': 'neutral',
            'sentiment_score': 0.0,
            'sentiment_confidence': 0.0,
            'created_at': datetime.now().isoformat(),
            'latitude': MACHU_PICCHU_LAT,
            'longitude': MACHU_PICCHU_LON,
            'record_type': 'weather_data',
            'scraped_at': datetime.now().isoformat()
        }
        df_weather = spark.createDataFrame([weather_row])
        df_unified = df_unified.unionByName(df_weather, allowMissingColumns=True)
    
    # Guardar
    print(f"\nGuardando dataset en {output_path}...")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    df_unified.write \
        .mode("overwrite") \
        .option("compression", "snappy") \
        .parquet(output_path)
    
    total_count = df_unified.count()
    print(f"\n✓ Dataset unificado creado exitosamente!")
    print(f"  Total de registros: {total_count}")
    print(f"  Ubicación: {output_path}")
    
    # Estadísticas
    print("\n" + "-" * 80)
    print("ESTADÍSTICAS DEL DATASET")
    print("-" * 80)
    print("\nPor fuente:")
    df_unified.groupBy("source").count().orderBy(col("count").desc()).show()
    
    print("\nPor tipo de registro:")
    df_unified.groupBy("record_type").count().orderBy(col("count").desc()).show()
    
    return df_unified


def main():
    """Función principal del pipeline completo."""
    print("=" * 80)
    print("PIPELINE COMPLETO: CUSCO - MACHU PICCHU")
    print("Sistema de Recomendación Turística Inteligente")
    print("=" * 80)
    
    # Crear sesión Spark
    spark = create_spark_session("CuscoCompletePipeline")
    
    try:
        # 1. Recolectar datos de APIs funcionales
        print("\n" + "=" * 80)
        print("RECOLECCIÓN DE DATOS")
        print("=" * 80)
        
        weather_data = get_cusco_weather_data()
        osm_places = get_cusco_osm_places()
        wikipedia_descriptions = get_cusco_wikipedia_descriptions()
        reddit_data = get_cusco_reddit_data()
        twitter_data = get_cusco_twitter_data()
        
        # 2. Crear eventos de fallback
        fallback_events = create_fallback_events()
        
        # 3. Cargar GeoNames de Cusco
        geonames_df = load_geonames_cusco_region(spark)
        
        # 4. Configurar rutas a datasets del Estado
        igp_path = os.getenv("IGP_PATH", "IGP_CatalogoEventosSismicosVolcanMisti_2024_Dataset_0.csv")
        inaigem_path = os.getenv("INAIGEM_PATH", "2 Dataset INAIGEM Palcacocha_PNDA_0.csv")
        
        # 5. Crear dataset unificado
        df_unified = create_unified_cusco_dataset(
            spark=spark,
            reddit_data=reddit_data,
            twitter_data=twitter_data,
            osm_places=osm_places,
            wikipedia_descriptions=wikipedia_descriptions,
            weather_data=weather_data,
            fallback_events=fallback_events,
            geonames_df=geonames_df,
            igp_path=igp_path if os.path.exists(igp_path) else None,
            inaigem_path=inaigem_path if os.path.exists(inaigem_path) else None,
            output_path="data/final/cusco_machupicchu_dataset.parquet"
        )
        
        print("\n" + "=" * 80)
        print("PIPELINE COMPLETADO EXITOSAMENTE")
        print("=" * 80)
        print("\nDataset final creado en:")
        print("  data/final/cusco_machupicchu_dataset.parquet")
        print("\nEste dataset está listo para:")
        print("  - Motor de recomendación con Collaborative Filtering")
        print("  - Análisis de sentimientos")
        print("  - Filtrado por clima y contexto")
        
    except Exception as e:
        print(f"\n❌ Error en el pipeline: {e}")
        import traceback
        traceback.print_exc()
    finally:
        spark.stop()


if __name__ == "__main__":
    main()

