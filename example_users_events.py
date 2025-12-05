"""
Ejemplo de uso del sistema de recolección de usuarios, comentarios y eventos
============================================================================
"""

import os
from spark_users_events_pipeline import (
    collect_tripadvisor_data,
    collect_reddit_data,
    collect_twitter_data,
    collect_meetup_data,
    collect_eventbrite_data,
    create_unified_dataset
)
from spark_data_pipeline import create_spark_session


def example_individual_scrapers():
    """Ejemplo: usar scrapers individualmente"""
    print("=" * 60)
    print("EJEMPLO 1: Scrapers Individuales")
    print("=" * 60)
    
    # TripAdvisor
    print("\n1. TripAdvisor:")
    try:
        reviews = scrape_tripadvisor_search("Machu Picchu", location="Peru", max_results=3)
        print(f"   ✓ {len(reviews)} reseñas encontradas")
        if reviews:
            print(f"   Ejemplo: {reviews[0].get('place_name', 'N/A')}")
    except Exception as e:
        print(f"   ✗ Error: {e}")
    
    # Reddit
    print("\n2. Reddit:")
    try:
        reddit_data = get_reddit_comments("peru travel", subreddit="travel", limit=10)
        print(f"   ✓ {len(reddit_data)} posts/comentarios encontrados")
        if reddit_data:
            print(f"   Ejemplo: {reddit_data[0].get('title', 'N/A')[:50]}...")
    except Exception as e:
        print(f"   ✗ Error: {e}")
    
    # Twitter (requiere token)
    print("\n3. Twitter:")
    if os.getenv("TWITTER_BEARER_TOKEN") or os.getenv("TWITTER_API_KEY"):
        try:
            tweets = get_twitter_posts("peru", max_results=10)
            print(f"   ✓ {len(tweets)} tweets encontrados")
            if tweets:
                print(f"   Ejemplo: {tweets[0].get('text', 'N/A')[:50]}...")
        except Exception as e:
            print(f"   ✗ Error: {e}")
    else:
        print("   ⚠ Tokens no configurados, omitiendo")
    
    # Meetup
    print("\n4. Meetup:")
    try:
        events = get_meetup_events(lat=-12.0464, lon=-77.0428, radius=50, max_results=10)
        print(f"   ✓ {len(events)} eventos encontrados")
        if events:
            print(f"   Ejemplo: {events[0].get('name', 'N/A')[:50]}...")
    except Exception as e:
        print(f"   ✗ Error: {e}")
    
    # Eventbrite
    print("\n5. Eventbrite:")
    try:
        events = get_eventbrite_events("Lima, Peru", max_results=10)
        print(f"   ✓ {len(events)} eventos encontrados")
        if events:
            print(f"   Ejemplo: {events[0].get('name', 'N/A')[:50]}...")
    except Exception as e:
        print(f"   ✗ Error: {e}")


def example_pipeline_complete():
    """Ejemplo: pipeline completo"""
    print("\n" + "=" * 60)
    print("EJEMPLO 2: Pipeline Completo")
    print("=" * 60)
    
    spark = create_spark_session("ExamplePipeline")
    
    try:
        # Recolectar datos (muestras pequeñas para el ejemplo)
        print("\nRecolectando datos...")
        tripadvisor = collect_tripadvisor_data(["Machu Picchu"])
        reddit = collect_reddit_data(["peru travel"])
        twitter = collect_twitter_data(["peru"])
        meetup = collect_meetup_data()
        eventbrite = collect_eventbrite_data("Lima, Peru")
        
        # Crear dataset unificado
        print("\nCreando dataset unificado...")
        df = create_unified_dataset(
            spark=spark,
            tripadvisor_reviews=tripadvisor,
            reddit_data=reddit,
            twitter_data=twitter,
            meetup_events=meetup,
            eventbrite_events=eventbrite,
            output_path="data/processed/spark_users_events_example.parquet"
        )
        
        # Mostrar estadísticas
        print("\n" + "-" * 60)
        print("ESTADÍSTICAS")
        print("-" * 60)
        print(f"\nTotal de registros: {df.count()}")
        
        print("\nPor fuente:")
        df.groupBy("source").count().orderBy(col("count").desc()).show()
        
        print("\nPor sentimiento:")
        df.filter(col("sentiment").isNotNull()).groupBy("sentiment").count().show()
        
    finally:
        spark.stop()


def example_sentiment_analysis():
    """Ejemplo: análisis de sentimientos"""
    print("\n" + "=" * 60)
    print("EJEMPLO 3: Análisis de Sentimientos")
    print("=" * 60)
    
    from modules.sentiment.sentiment_analyzer import analyze_sentiment_simple
    
    texts = [
        "Excelente lugar, muy recomendado!",
        "Terrible experiencia, no volvería",
        "Está bien, nada especial",
        "Me encantó la comida y el servicio",
        "Muy caro y el servicio fue pésimo"
    ]
    
    print("\nAnalizando textos:")
    for text in texts:
        result = analyze_sentiment_simple(text)
        print(f"\n  Texto: {text}")
        print(f"  Sentimiento: {result['sentiment']}")
        print(f"  Score: {result['sentiment_score']}")
        print(f"  Confianza: {result['confidence']}")


if __name__ == "__main__":
    # Importar funciones necesarias
    from modules.scrapers.tripadvisor_scraper import scrape_tripadvisor_search
    from modules.scrapers.reddit_scraper import get_reddit_comments
    from modules.scrapers.twitter_scraper import get_twitter_posts
    from modules.scrapers.meetup_scraper import get_meetup_events
    from modules.scrapers.eventbrite_scraper import get_eventbrite_events
    from pyspark.sql.functions import col
    
    print("\n" + "=" * 60)
    print("EJEMPLOS DE USO: SISTEMA DE RECOLECCIÓN")
    print("=" * 60)
    
    # Ejemplo 1: Scrapers individuales
    try:
        example_individual_scrapers()
    except Exception as e:
        print(f"Error en ejemplo 1: {e}")
    
    # Ejemplo 2: Pipeline completo
    try:
        example_pipeline_complete()
    except Exception as e:
        print(f"Error en ejemplo 2: {e}")
    
    # Ejemplo 3: Análisis de sentimientos
    try:
        example_sentiment_analysis()
    except Exception as e:
        print(f"Error en ejemplo 3: {e}")
    
    print("\n" + "=" * 60)
    print("EJEMPLOS COMPLETADOS")
    print("=" * 60)

