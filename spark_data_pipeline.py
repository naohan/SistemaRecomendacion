"""
Sistema de Recomendación Turística - Pipeline de Datos con Apache Spark
=======================================================================
Este módulo recolecta y procesa datos turísticos, ambientales, geográficos
y geofísicos desde fuentes oficiales y datasets del Estado usando Apache Spark.

Fuentes de datos:
- OpenWeather OneCall API
- Overpass (OpenStreetMap)
- GeoNames (PE.txt)
- Wikipedia / MediaWiki API
- Dataset INAIGEM: Palcacocha_PNDA_0
- Dataset IGP: CatalogoEventosSismicosVolcanMisti_2024_Dataset_0
"""

import os
import json
import requests
from typing import Dict, List, Optional, Any
from datetime import datetime
import pandas as pd

# Cargar tokens desde .env si existe
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv es opcional

from pyspark.sql import SparkSession, DataFrame
from pyspark.sql.functions import (
    col, lit, when, regexp_replace, trim, lower, 
    to_timestamp, to_date, round as spark_round,
    struct, array, udf, explode
)
from pyspark.sql.types import (
    StructType, StructField, StringType, DoubleType, 
    IntegerType, TimestampType, ArrayType, MapType
)


# Configuración de Spark
def create_spark_session(app_name: str = "TourismRecommendationSystem") -> SparkSession:
    """Crea y configura una sesión de Spark."""
    import platform
    import sys
    import os
    
    # Configurar Python para Spark workers (crítico en Windows)
    python_exe = sys.executable  # Python del venv actual
    os.environ['PYSPARK_PYTHON'] = python_exe
    os.environ['PYSPARK_DRIVER_PYTHON'] = python_exe
    
    spark_builder = SparkSession.builder \
        .appName(app_name) \
        .config("spark.sql.adaptive.enabled", "true") \
        .config("spark.sql.adaptive.coalescePartitions.enabled", "true") \
        .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer") \
        .config("spark.pyspark.python", python_exe) \
        .config("spark.pyspark.driver.python", python_exe) \
        .config("spark.sql.execution.pyspark.udf.faulthandler.enabled", "true") \
        .config("spark.python.worker.faulthandler.enabled", "true") \
        .config("spark.sql.execution.arrow.pyspark.enabled", "false") \
        .config("spark.sql.execution.arrow.maxRecordsPerBatch", "1000")
    
    # Configuración específica para Windows
    if platform.system() == "Windows":
        # Deshabilitar winutils (no necesario para operaciones básicas)
        spark_builder.config("spark.sql.warehouse.dir", "file:///${system:user.dir}/spark-warehouse") \
            .config("spark.hadoop.fs.defaultFS", "file:///") \
            .config("spark.sql.adaptive.skewJoin.enabled", "false") \
            .config("spark.executor.memory", "2g") \
            .config("spark.driver.memory", "2g") \
            .config("spark.executor.cores", "2") \
            .config("spark.default.parallelism", "4")
        
        # Configurar Java para Windows
        if "HADOOP_HOME" not in os.environ:
            # Usar configuración local sin Hadoop
            spark_builder.config("spark.hadoop.mapreduce.fileoutputcommitter.algorithm.version", "2")
    
    spark = spark_builder.getOrCreate()
    
    spark.sparkContext.setLogLevel("WARN")
    return spark


# ============================================================================
# FUNCIONES PARA CARGAR DATASETS CON SPARK
# ============================================================================

def load_geonames_spark(spark: SparkSession, file_path: str = "PE.txt") -> DataFrame:
    """
    Carga y procesa el archivo GeoNames (PE.txt) usando Spark.
    
    Formato esperado (tab-separated):
    geonameid, name, asciiname, alternatenames, latitude, longitude,
    feature class, feature code, country code, admin1 code, admin2 code,
    admin3 code, admin4 code, population, elevation, dem, timezone, modification date
    """
    print(f"Cargando GeoNames desde {file_path}...")
    
    # Definir esquema para GeoNames
    geonames_schema = StructType([
        StructField("geonameid", IntegerType(), True),
        StructField("name", StringType(), True),
        StructField("asciiname", StringType(), True),
        StructField("alternatenames", StringType(), True),
        StructField("latitude", DoubleType(), True),
        StructField("longitude", DoubleType(), True),
        StructField("feature_class", StringType(), True),
        StructField("feature_code", StringType(), True),
        StructField("country_code", StringType(), True),
        StructField("admin1_code", StringType(), True),
        StructField("admin2_code", StringType(), True),
        StructField("admin3_code", StringType(), True),
        StructField("admin4_code", StringType(), True),
        StructField("population", IntegerType(), True),
        StructField("elevation", IntegerType(), True),
        StructField("dem", IntegerType(), True),
        StructField("timezone", StringType(), True),
        StructField("modification_date", StringType(), True)
    ])
    
    # Leer archivo tab-separated
    df = spark.read \
        .option("sep", "\t") \
        .option("header", False) \
        .option("nullValue", "") \
        .option("emptyValue", "") \
        .schema(geonames_schema) \
        .csv(file_path)
    
    # Limpiar y transformar datos
    df_clean = df \
        .withColumn("name", trim(col("name"))) \
        .withColumn("asciiname", trim(col("asciiname"))) \
        .withColumn("latitude", col("latitude").cast(DoubleType())) \
        .withColumn("longitude", col("longitude").cast(DoubleType())) \
        .withColumn("population", when(col("population").isNull(), 0).otherwise(col("population"))) \
        .withColumn("elevation", when(col("elevation").isNull(), 0).otherwise(col("elevation"))) \
        .withColumn("data_source", lit("geonames")) \
        .withColumn("loaded_at", lit(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))) \
        .filter(col("latitude").isNotNull() & col("longitude").isNotNull()) \
        .filter((col("latitude") >= -20) & (col("latitude") <= 0)) \
        .filter((col("longitude") >= -85) & (col("longitude") <= -68))
    
    # Redondear coordenadas para joins
    df_clean = df_clean \
        .withColumn("lat_rounded", spark_round(col("latitude"), 4)) \
        .withColumn("lon_rounded", spark_round(col("longitude"), 4))
    
    print(f"GeoNames cargado: {df_clean.count()} registros")
    return df_clean


def load_inaigem_spark(spark: SparkSession, file_path: str) -> DataFrame:
    """
    Carga y procesa el dataset INAIGEM (Palcacocha_PNDA_0) usando Spark.
    
    Asume formato CSV con datos de glaciares y lagunas.
    """
    print(f"Cargando dataset INAIGEM desde {file_path}...")
    
    try:
        # Intentar leer con header
        df = spark.read \
            .option("header", True) \
            .option("inferSchema", True) \
            .option("nullValue", "NULL") \
            .option("emptyValue", "") \
            .csv(file_path)
        
        # Normalizar nombres de columnas
        for col_name in df.columns:
            df = df.withColumnRenamed(col_name, col_name.lower().replace(" ", "_"))
        
        # Buscar columnas de latitud/longitud (variaciones comunes)
        lat_cols = [c for c in df.columns if "lat" in c.lower() or "latitude" in c.lower()]
        lon_cols = [c for c in df.columns if "lon" in c.lower() or "longitude" in c.lower() or "lng" in c.lower()]
        
        if lat_cols and lon_cols:
            df = df \
                .withColumnRenamed(lat_cols[0], "latitude") \
                .withColumnRenamed(lon_cols[0], "longitude") \
                .withColumn("latitude", col("latitude").cast(DoubleType())) \
                .withColumn("longitude", col("longitude").cast(DoubleType()))
        else:
            # Si no hay coordenadas, crear columnas dummy
            df = df \
                .withColumn("latitude", lit(None).cast(DoubleType())) \
                .withColumn("longitude", lit(None).cast(DoubleType()))
        
        # Limpiar y transformar
        df_clean = df \
            .withColumn("data_source", lit("inaigem")) \
            .withColumn("loaded_at", lit(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))) \
            .filter(col("latitude").isNotNull() | col("longitude").isNotNull())
        
        # Redondear coordenadas
        df_clean = df_clean \
            .withColumn("lat_rounded", 
                       when(col("latitude").isNotNull(), 
                            spark_round(col("latitude"), 4))
                       .otherwise(None)) \
            .withColumn("lon_rounded",
                       when(col("longitude").isNotNull(),
                            spark_round(col("longitude"), 4))
                       .otherwise(None))
        
        print(f"INAIGEM cargado: {df_clean.count()} registros")
        return df_clean
        
    except Exception as e:
        print(f"Error cargando INAIGEM: {e}")
        # Retornar DataFrame vacío con esquema básico
        schema = StructType([
            StructField("latitude", DoubleType(), True),
            StructField("longitude", DoubleType(), True),
            StructField("data_source", StringType(), True),
            StructField("loaded_at", StringType(), True),
            StructField("lat_rounded", DoubleType(), True),
            StructField("lon_rounded", DoubleType(), True)
        ])
        return spark.createDataFrame([], schema)


def load_igp_spark(spark: SparkSession, file_path: str) -> DataFrame:
    """
    Carga y procesa el dataset IGP (CatalogoEventosSismicosVolcanMisti_2024_Dataset_0) usando Spark.
    
    Asume formato CSV con datos sísmicos y volcánicos.
    """
    print(f"Cargando dataset IGP desde {file_path}...")
    
    try:
        # Intentar leer con header
        df = spark.read \
            .option("header", True) \
            .option("inferSchema", True) \
            .option("nullValue", "NULL") \
            .option("emptyValue", "") \
            .csv(file_path)
        
        # Normalizar nombres de columnas
        for col_name in df.columns:
            df = df.withColumnRenamed(col_name, col_name.lower().replace(" ", "_"))
        
        # Buscar columnas de latitud/longitud
        lat_cols = [c for c in df.columns if "lat" in c.lower() or "latitude" in c.lower()]
        lon_cols = [c for c in df.columns if "lon" in c.lower() or "longitude" in c.lower() or "lng" in c.lower()]
        
        # Buscar columnas de fecha/hora
        date_cols = [c for c in df.columns if "fecha" in c.lower() or "date" in c.lower() or "time" in c.lower()]
        
        if lat_cols and lon_cols:
            df = df \
                .withColumnRenamed(lat_cols[0], "latitude") \
                .withColumnRenamed(lon_cols[0], "longitude") \
                .withColumn("latitude", col("latitude").cast(DoubleType())) \
                .withColumn("longitude", col("longitude").cast(DoubleType()))
        else:
            df = df \
                .withColumn("latitude", lit(None).cast(DoubleType())) \
                .withColumn("longitude", lit(None).cast(DoubleType()))
        
        # Procesar fechas si existen
        if date_cols:
            try:
                df = df.withColumn("event_date", 
                                  to_timestamp(col(date_cols[0]), "yyyy-MM-dd HH:mm:ss"))
            except:
                try:
                    df = df.withColumn("event_date",
                                      to_date(col(date_cols[0]), "yyyy-MM-dd"))
                except:
                    df = df.withColumn("event_date", lit(None).cast(TimestampType()))
        else:
            df = df.withColumn("event_date", lit(None).cast(TimestampType()))
        
        # Limpiar y transformar
        df_clean = df \
            .withColumn("data_source", lit("igp")) \
            .withColumn("loaded_at", lit(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))) \
            .filter(col("latitude").isNotNull() | col("longitude").isNotNull())
        
        # Redondear coordenadas
        df_clean = df_clean \
            .withColumn("lat_rounded",
                       when(col("latitude").isNotNull(),
                            spark_round(col("latitude"), 4))
                       .otherwise(None)) \
            .withColumn("lon_rounded",
                       when(col("longitude").isNotNull(),
                            spark_round(col("longitude"), 4))
                       .otherwise(None))
        
        print(f"IGP cargado: {df_clean.count()} registros")
        return df_clean
        
    except Exception as e:
        print(f"Error cargando IGP: {e}")
        # Retornar DataFrame vacío con esquema básico
        schema = StructType([
            StructField("latitude", DoubleType(), True),
            StructField("longitude", DoubleType(), True),
            StructField("event_date", TimestampType(), True),
            StructField("data_source", StringType(), True),
            StructField("loaded_at", StringType(), True),
            StructField("lat_rounded", DoubleType(), True),
            StructField("lon_rounded", DoubleType(), True)
        ])
        return spark.createDataFrame([], schema)


# ============================================================================
# FUNCIONES PARA APIS EXTERNAS
# ============================================================================

def get_weather(lat: float, lon: float, api_key: Optional[str] = None) -> Dict[str, Any]:
    """
    Obtiene datos del clima desde OpenWeather OneCall API.
    
    Args:
        lat: Latitud
        lon: Longitud
        api_key: API key de OpenWeather (o desde variable de entorno)
    
    Returns:
        Diccionario con datos del clima o None si hay error
    """
    if api_key is None:
        api_key = os.getenv("OPENWEATHER_API_KEY")
    
    if not api_key:
        print("Advertencia: OPENWEATHER_API_KEY no configurada")
        return None
    
    try:
        # Intentar primero con OneCall API 2.5 (puede requerir suscripción)
        url = "https://api.openweathermap.org/data/2.5/onecall"
        params = {
            "lat": lat,
            "lon": lon,
            "appid": api_key,
            "units": "metric",
            "lang": "es"
        }
        
        response = requests.get(url, params=params, timeout=10)
        
        # Si OneCall falla (401), usar Current Weather API (siempre disponible en plan free)
        if response.status_code == 401:
            print(f"  OneCall no disponible, usando Current Weather API...")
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
        
        # Extraer información relevante (compatible con ambas APIs)
        if "current" in data:
            # OneCall API
            current = data.get("current", {})
        else:
            # Current Weather API
            current = data
        
        weather_info = {
            "temperature": current.get("temp") or current.get("main", {}).get("temp"),
            "feels_like": current.get("feels_like") or current.get("main", {}).get("feels_like"),
            "humidity": current.get("humidity") or current.get("main", {}).get("humidity"),
            "pressure": current.get("pressure") or current.get("main", {}).get("pressure"),
            "wind_speed": current.get("wind_speed") or current.get("wind", {}).get("speed"),
            "wind_direction": current.get("wind_deg") or current.get("wind", {}).get("deg"),
            "clouds": current.get("clouds") or (current.get("clouds", {}) if isinstance(current.get("clouds"), dict) else current.get("clouds", 0)),
            "visibility": current.get("visibility"),
            "uv_index": current.get("uvi"),
            "weather_main": (current.get("weather", [{}])[0].get("main", "") if current.get("weather") else "") or (data.get("weather", [{}])[0].get("main", "") if data.get("weather") else ""),
            "weather_description": (current.get("weather", [{}])[0].get("description", "") if current.get("weather") else "") or (data.get("weather", [{}])[0].get("description", "") if data.get("weather") else ""),
            "timestamp": current.get("dt") or data.get("dt"),
            "latitude": lat,
            "longitude": lon
        }
        
        return weather_info
        
    except requests.exceptions.RequestException as e:
        print(f"Error obteniendo datos del clima para ({lat}, {lon}): {e}")
        return None
    except Exception as e:
        print(f"Error procesando datos del clima: {e}")
        return None


def get_overpass_places(lat: float, lon: float, radius: int = 5000) -> List[Dict[str, Any]]:
    """
    Obtiene lugares de interés desde Overpass (OpenStreetMap).
    
    Args:
        lat: Latitud
        lon: Longitud
        radius: Radio de búsqueda en metros (default: 5000)
    
    Returns:
        Lista de diccionarios con lugares encontrados
    """
    try:
        # Query Overpass optimizada para lugares turísticos (más ligera)
        query = f"""
        [out:json][timeout:25];
        (
          node["tourism"](around:{radius},{lat},{lon});
          way["tourism"](around:{radius},{lat},{lon});
        );
        out;
        """
        
        # Usar servidor alternativo más estable
        url = "https://overpass.kumi.systems/api/interpreter"
        
        headers = {
            'User-Agent': 'CuscoTourismRecommender/1.0',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        response = requests.post(url, data=query, headers=headers, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        places = []
        
        for element in data.get("elements", []):
            if element.get("type") in ["node", "way", "relation"]:
                tags = element.get("tags", {})
                place_info = {
                    "osm_id": element.get("id"),
                    "osm_type": element.get("type"),
                    "name": tags.get("name", ""),
                    "tourism": tags.get("tourism", ""),
                    "amenity": tags.get("amenity", ""),
                    "latitude": element.get("lat") or (element.get("center", {}).get("lat") if element.get("center") else None),
                    "longitude": element.get("lon") or (element.get("center", {}).get("lon") if element.get("center") else None),
                    "category": tags.get("tourism") or tags.get("amenity", ""),
                    "description": tags.get("description", "")
                }
                
                if place_info["latitude"] and place_info["longitude"]:
                    places.append(place_info)
        
        return places
        
    except requests.exceptions.RequestException as e:
        print(f"Error obteniendo datos de Overpass para ({lat}, {lon}): {e}")
        return []
    except Exception as e:
        print(f"Error procesando datos de Overpass: {e}")
        return []


def get_wikipedia_description(place_name: str, lat: float = None, lon: float = None) -> Dict[str, Any]:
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
            "prop": "extracts|coordinates",
            "exintro": True,
            "explaintext": True,
            "exchars": 500
        }
        
        # User-Agent obligatorio para Wikipedia API
        headers = {
            "User-Agent": "CuscoTourismRecommender/1.0 (fssfgfgu@gmail.com)"
        }
        
        response = requests.get(search_url, params=extract_params, headers=headers, timeout=10)
        response.raise_for_status()
        
        pages = response.json().get("query", {}).get("pages", {})
        page_data = list(pages.values())[0] if pages else {}
        
        wikipedia_info = {
            "title": page_data.get("title", ""),
            "extract": page_data.get("extract", ""),
            "page_id": page_data.get("pageid"),
            "coordinates": page_data.get("coordinates", [{}])[0] if page_data.get("coordinates") else {}
        }
        
        return wikipedia_info
        
    except requests.exceptions.RequestException as e:
        print(f"Error obteniendo datos de Wikipedia para '{place_name}': {e}")
        return None
    except Exception as e:
        print(f"Error procesando datos de Wikipedia: {e}")
        return None


# ============================================================================
# FUNCIÓN PRINCIPAL DE INTEGRACIÓN
# ============================================================================

def create_unified_dataset(
    spark: SparkSession,
    geonames_path: str = "PE.txt",
    inaigem_path: Optional[str] = None,
    igp_path: Optional[str] = None,
    sample_size: Optional[int] = None,
    output_path: str = "data/processed/context_dataset_spark.parquet"
) -> DataFrame:
    """
    Crea un dataset unificado integrando todas las fuentes de datos.
    
    Args:
        spark: Sesión de Spark
        geonames_path: Ruta al archivo GeoNames
        inaigem_path: Ruta al dataset INAIGEM (opcional)
        igp_path: Ruta al dataset IGP (opcional)
        sample_size: Tamaño de muestra para procesar (None = todos)
        output_path: Ruta donde guardar el dataset final
    
    Returns:
        DataFrame Spark unificado
    """
    print("=" * 80)
    print("INICIANDO PIPELINE DE INTEGRACIÓN DE DATOS")
    print("=" * 80)
    
    # 1. Cargar GeoNames (base de datos geográfica)
    print("\n[1/5] Cargando GeoNames...")
    df_geonames = load_geonames_spark(spark, geonames_path)
    
    if sample_size:
        df_geonames = df_geonames.limit(sample_size)
    
    # 2. Cargar INAIGEM si está disponible
    print("\n[2/5] Cargando INAIGEM...")
    if inaigem_path and os.path.exists(inaigem_path):
        df_inaigem = load_inaigem_spark(spark, inaigem_path)
    else:
        print("  Dataset INAIGEM no encontrado, omitiendo...")
        df_inaigem = None
    
    # 3. Cargar IGP si está disponible
    print("\n[3/5] Cargando IGP...")
    if igp_path and os.path.exists(igp_path):
        df_igp = load_igp_spark(spark, igp_path)
    else:
        print("  Dataset IGP no encontrado, omitiendo...")
        df_igp = None
    
    # 4. Unificar DataFrames por coordenadas
    print("\n[4/5] Unificando datasets...")
    
    # Usar GeoNames como base
    df_unified = df_geonames.select(
        col("geonameid").alias("id"),
        col("name"),
        col("asciiname"),
        col("latitude"),
        col("longitude"),
        col("lat_rounded"),
        col("lon_rounded"),
        col("feature_class"),
        col("feature_code"),
        col("population"),
        col("elevation"),
        col("timezone"),
        col("data_source"),
        col("loaded_at")
    )
    
    # Agregar datos de INAIGEM si existen
    if df_inaigem is not None and df_inaigem.count() > 0:
        df_unified = df_unified.unionByName(
            df_inaigem.select(
                col("latitude"),
                col("longitude"),
                col("lat_rounded"),
                col("lon_rounded"),
                lit(None).cast(IntegerType()).alias("id"),
                lit("INAIGEM Location").alias("name"),
                lit("INAIGEM Location").alias("asciiname"),
                lit(None).cast(StringType()).alias("feature_class"),
                lit(None).cast(StringType()).alias("feature_code"),
                lit(0).cast(IntegerType()).alias("population"),
                lit(0).cast(IntegerType()).alias("elevation"),
                lit("America/Lima").cast(StringType()).alias("timezone"),
                col("data_source"),
                col("loaded_at")
            ),
            allowMissingColumns=True
        )
    
    # Agregar datos de IGP si existen
    if df_igp is not None and df_igp.count() > 0:
        df_unified = df_unified.unionByName(
            df_igp.select(
                col("latitude"),
                col("longitude"),
                col("lat_rounded"),
                col("lon_rounded"),
                lit(None).cast(IntegerType()).alias("id"),
                lit("IGP Event").alias("name"),
                lit("IGP Event").alias("asciiname"),
                lit(None).cast(StringType()).alias("feature_class"),
                lit(None).cast(StringType()).alias("feature_code"),
                lit(0).cast(IntegerType()).alias("population"),
                lit(0).cast(IntegerType()).alias("elevation"),
                lit("America/Lima").cast(StringType()).alias("timezone"),
                col("data_source"),
                col("loaded_at")
            ),
            allowMissingColumns=True
        )
    
    # 5. Agregar columnas para datos de APIs (estructura preparada)
    print("\n[5/5] Preparando estructura para datos de APIs...")
    df_unified = df_unified \
        .withColumn("weather_data", lit(None).cast(MapType(StringType(), StringType()))) \
        .withColumn("overpass_places", lit(None).cast(ArrayType(MapType(StringType(), StringType())))) \
        .withColumn("wikipedia_info", lit(None).cast(MapType(StringType(), StringType())))
    
    # Crear directorio de salida si no existe
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Guardar dataset unificado
    print(f"\nGuardando dataset unificado en {output_path}...")
    df_unified.write \
        .mode("overwrite") \
        .option("compression", "snappy") \
        .parquet(output_path)
    
    print(f"\n✓ Dataset unificado creado exitosamente!")
    print(f"  Total de registros: {df_unified.count()}")
    print(f"  Ubicación: {output_path}")
    
    return df_unified


def enrich_with_apis(
    spark: SparkSession,
    df: DataFrame,
    sample_size: int = 100,
    output_path: str = "data/processed/context_dataset_spark_enriched.parquet"
) -> DataFrame:
    """
    Enriquece el dataset con datos de APIs externas.
    
    NOTA: Esta función procesa una muestra debido a las limitaciones de rate limiting
    de las APIs. Para producción, considerar procesamiento por lotes o async.
    """
    print("\n" + "=" * 80)
    print("ENRIQUECIENDO DATASET CON DATOS DE APIs")
    print("=" * 80)
    
    # Convertir a Pandas para procesamiento de APIs (muestra pequeña)
    print(f"\nProcesando muestra de {sample_size} registros...")
    df_sample = df.limit(sample_size)
    pdf = df_sample.toPandas()
    
    # Procesar cada registro
    enriched_data = []
    for idx, row in pdf.iterrows():
        if idx % 10 == 0:
            print(f"  Procesando registro {idx + 1}/{len(pdf)}...")
        
        lat = row.get("latitude")
        lon = row.get("longitude")
        name = row.get("name", "")
        
        if pd.isna(lat) or pd.isna(lon):
            continue
        
        # Obtener datos de APIs
        weather = get_weather(lat, lon)
        overpass = get_overpass_places(lat, lon, radius=2000)
        wikipedia = get_wikipedia_description(name, lat, lon) if name else None
        
        # Agregar datos al registro
        row_dict = row.to_dict()
        row_dict["weather_data"] = json.dumps(weather) if weather else None
        row_dict["overpass_places"] = json.dumps(overpass) if overpass else None
        row_dict["wikipedia_info"] = json.dumps(wikipedia) if wikipedia else None
        
        enriched_data.append(row_dict)
    
    # Convertir de vuelta a Spark DataFrame
    if enriched_data:
        df_enriched = spark.createDataFrame(enriched_data)
        
        # Guardar
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        df_enriched.write \
            .mode("overwrite") \
            .option("compression", "snappy") \
            .parquet(output_path)
        
        print(f"\n✓ Dataset enriquecido guardado en {output_path}")
        return df_enriched
    else:
        print("\n⚠ No se pudieron enriquecer datos")
        return df


# ============================================================================
# FUNCIÓN MAIN
# ============================================================================

def main():
    """Función principal para ejecutar el pipeline completo."""
    # Crear sesión Spark
    spark = create_spark_session()
    
    try:
        # Configurar rutas (ajustar según ubicación real de los archivos)
        geonames_path = "PE.txt"
        inaigem_path = os.getenv("INAIGEM_PATH", "data/raw/Palcacocha_PNDA_0.csv")
        igp_path = os.getenv("IGP_PATH", "data/raw/CatalogoEventosSismicosVolcanMisti_2024_Dataset_0.csv")
        output_path = "data/processed/context_dataset_spark.parquet"
        
        # Crear dataset unificado
        df_unified = create_unified_dataset(
            spark=spark,
            geonames_path=geonames_path,
            inaigem_path=inaigem_path if os.path.exists(inaigem_path) else None,
            igp_path=igp_path if os.path.exists(igp_path) else None,
            output_path=output_path
        )
        
        # Opcional: Enriquecer con APIs (muestra pequeña)
        if os.getenv("ENRICH_WITH_APIS", "false").lower() == "true":
            enrich_with_apis(
                spark=spark,
                df=df_unified,
                sample_size=50,  # Procesar solo 50 registros para evitar rate limits
                output_path="data/processed/context_dataset_spark_enriched.parquet"
            )
        
        print("\n" + "=" * 80)
        print("PIPELINE COMPLETADO EXITOSAMENTE")
        print("=" * 80)
        
    except Exception as e:
        print(f"\n❌ Error en el pipeline: {e}")
        import traceback
        traceback.print_exc()
    finally:
        spark.stop()


if __name__ == "__main__":
    main()

