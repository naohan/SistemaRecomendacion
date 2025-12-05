"""
Ejemplo de uso del pipeline de datos Spark
===========================================
Este script muestra cómo usar las funciones del módulo spark_data_pipeline
"""

from spark_data_pipeline import (
    create_spark_session,
    load_geonames_spark,
    load_inaigem_spark,
    load_igp_spark,
    create_unified_dataset,
    get_weather,
    get_overpass_places,
    get_wikipedia_description,
    enrich_with_apis
)
from pyspark.sql.functions import col
import os


def example_basic_usage():
    """Ejemplo básico: cargar y procesar GeoNames"""
    print("=" * 60)
    print("EJEMPLO 1: Cargar GeoNames")
    print("=" * 60)
    
    spark = create_spark_session("ExampleGeoNames")
    
    try:
        # Cargar GeoNames
        df_geonames = load_geonames_spark(spark, "PE.txt")
        
        # Mostrar estadísticas
        print(f"\nTotal de registros: {df_geonames.count()}")
        print("\nPrimeros 5 registros:")
        df_geonames.select("name", "latitude", "longitude", "feature_class", "population").show(5)
        
        # Filtrar lugares con población
        df_populated = df_geonames.filter(col("population") > 0)
        print(f"\nLugares con población: {df_populated.count()}")
        
    finally:
        spark.stop()


def example_api_usage():
    """Ejemplo: usar APIs externas"""
    print("\n" + "=" * 60)
    print("EJEMPLO 2: Usar APIs Externas")
    print("=" * 60)
    
    # Coordenadas de Machu Picchu
    lat = -13.1631
    lon = -72.5450
    
    # Obtener datos del clima
    print("\n1. Obteniendo datos del clima...")
    weather = get_weather(lat, lon)
    if weather:
        print(f"   Temperatura: {weather.get('temperature')}°C")
        print(f"   Condiciones: {weather.get('weather_description')}")
        print(f"   Humedad: {weather.get('humidity')}%")
    
    # Obtener lugares de interés
    print("\n2. Obteniendo lugares de interés (Overpass)...")
    places = get_overpass_places(lat, lon, radius=5000)
    print(f"   Lugares encontrados: {len(places)}")
    for place in places[:3]:  # Mostrar primeros 3
        print(f"   - {place.get('name', 'Sin nombre')}: {place.get('category', 'N/A')}")
    
    # Obtener información de Wikipedia
    print("\n3. Obteniendo información de Wikipedia...")
    wiki = get_wikipedia_description("Machu Picchu", lat, lon)
    if wiki:
        print(f"   Título: {wiki.get('title')}")
        extract = wiki.get('extract', '')[:200]
        print(f"   Extracto: {extract}...")


def example_unified_pipeline():
    """Ejemplo: pipeline completo unificado"""
    print("\n" + "=" * 60)
    print("EJEMPLO 3: Pipeline Unificado Completo")
    print("=" * 60)
    
    spark = create_spark_session("ExampleUnified")
    
    try:
        # Configurar rutas
        geonames_path = "PE.txt"
        inaigem_path = os.getenv("INAIGEM_PATH", "data/raw/Palcacocha_PNDA_0.csv")
        igp_path = os.getenv("IGP_PATH", "data/raw/CatalogoEventosSismicosVolcanMisti_2024_Dataset_0.csv")
        
        # Crear dataset unificado
        df_unified = create_unified_dataset(
            spark=spark,
            geonames_path=geonames_path,
            inaigem_path=inaigem_path if os.path.exists(inaigem_path) else None,
            igp_path=igp_path if os.path.exists(igp_path) else None,
            sample_size=1000,  # Procesar solo 1000 registros para el ejemplo
            output_path="data/processed/context_dataset_spark_example.parquet"
        )
        
        # Mostrar estadísticas
        print(f"\n✓ Dataset unificado creado")
        print(f"  Total de registros: {df_unified.count()}")
        print(f"  Fuentes de datos:")
        df_unified.groupBy("data_source").count().show()
        
        # Mostrar algunos registros
        print("\nMuestra de datos:")
        df_unified.select(
            "name", "latitude", "longitude", "data_source", "population"
        ).show(10)
        
    finally:
        spark.stop()


def example_enrichment():
    """Ejemplo: enriquecer dataset con APIs"""
    print("\n" + "=" * 60)
    print("EJEMPLO 4: Enriquecimiento con APIs")
    print("=" * 60)
    
    spark = create_spark_session("ExampleEnrichment")
    
    try:
        # Cargar dataset existente
        df = spark.read.parquet("data/processed/context_dataset_spark_example.parquet")
        
        # Enriquecer con APIs (muestra pequeña)
        df_enriched = enrich_with_apis(
            spark=spark,
            df=df,
            sample_size=10,  # Solo 10 registros para evitar rate limits
            output_path="data/processed/context_dataset_spark_enriched_example.parquet"
        )
        
        print(f"\n✓ Dataset enriquecido")
        print(f"  Registros enriquecidos: {df_enriched.count()}")
        
    except FileNotFoundError:
        print("⚠ Dataset base no encontrado. Ejecutar ejemplo 3 primero.")
    finally:
        spark.stop()


if __name__ == "__main__":
    # Ejecutar ejemplos
    print("\n" + "=" * 60)
    print("EJEMPLOS DE USO DEL PIPELINE SPARK")
    print("=" * 60)
    
    # Ejemplo 1: Uso básico
    try:
        example_basic_usage()
    except Exception as e:
        print(f"Error en ejemplo 1: {e}")
    
    # Ejemplo 2: APIs (requiere OPENWEATHER_API_KEY)
    if os.getenv("OPENWEATHER_API_KEY"):
        try:
            example_api_usage()
        except Exception as e:
            print(f"Error en ejemplo 2: {e}")
    else:
        print("\n⚠ Ejemplo 2 omitido: OPENWEATHER_API_KEY no configurada")
    
    # Ejemplo 3: Pipeline unificado
    try:
        example_unified_pipeline()
    except Exception as e:
        print(f"Error en ejemplo 3: {e}")
    
    # Ejemplo 4: Enriquecimiento
    try:
        example_enrichment()
    except Exception as e:
        print(f"Error en ejemplo 4: {e}")
    
    print("\n" + "=" * 60)
    print("EJEMPLOS COMPLETADOS")
    print("=" * 60)

