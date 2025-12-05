"""
Ejemplo de uso del Motor de Recomendación
=========================================
"""

from spark_data_pipeline import create_spark_session
from modules.recommendation.collaborative_filtering import CollaborativeFiltering
from spark_recommendation_engine import (
    load_datasets,
    prepare_recommendation_data,
    compare_methods
)
import os


def example_basic_recommendation():
    """Ejemplo básico de recomendación"""
    print("=" * 60)
    print("EJEMPLO 1: Recomendación Básica")
    print("=" * 60)
    
    spark = create_spark_session("ExampleBasic")
    
    try:
        # Cargar datos
        _, users_events_df = load_datasets(spark)
        
        if users_events_df is None:
            print("⚠ Dataset no encontrado. Ejecutar pipeline primero.")
            return
        
        # Preparar datos
        df_prepared = prepare_recommendation_data(users_events_df)
        
        # Construir matriz
        cf_engine = CollaborativeFiltering(spark)
        matrix_df = cf_engine.build_matrix(
            df_prepared,
            user_col="username",
            item_col="id",
            rating_col="rating"
        )
        
        # Obtener un usuario de ejemplo
        sample_user = matrix_df.select("username").distinct().first()["username"]
        print(f"\nGenerando recomendaciones para: {sample_user}")
        
        # Generar recomendaciones
        recommendations = cf_engine.recommend(
            user_id=sample_user,
            method="pearson",
            top_n=5
        )
        
        print(f"\n✓ {len(recommendations)} recomendaciones generadas:")
        for i, rec in enumerate(recommendations, 1):
            print(f"  {i}. Item: {rec['item_id']}")
            print(f"     Score: {rec['score']:.3f}")
            print(f"     Usuarios similares: {rec['num_similar_users']}")
        
    finally:
        spark.stop()


def example_compare_methods():
    """Ejemplo: comparar diferentes métodos"""
    print("\n" + "=" * 60)
    print("EJEMPLO 2: Comparar Métodos de Similitud")
    print("=" * 60)
    
    spark = create_spark_session("ExampleCompare")
    
    try:
        # Cargar y preparar datos
        _, users_events_df = load_datasets(spark)
        
        if users_events_df is None:
            print("⚠ Dataset no encontrado.")
            return
        
        df_prepared = prepare_recommendation_data(users_events_df)
        
        # Construir matriz
        cf_engine = CollaborativeFiltering(spark)
        matrix_df = cf_engine.build_matrix(df_prepared)
        
        # Obtener usuario de ejemplo
        sample_user = matrix_df.select("username").distinct().first()["username"]
        print(f"\nComparando métodos para usuario: {sample_user}")
        
        # Comparar métodos
        methods = ["pearson", "cosine", "euclidean", "manhattan"]
        
        for method in methods:
            print(f"\n--- {method.upper()} ---")
            try:
                recommendations = cf_engine.recommend(
                    user_id=sample_user,
                    method=method,
                    top_n=3
                )
                
                if recommendations:
                    for rec in recommendations:
                        print(f"  Item: {rec['item_id'][:30]}, Score: {rec['score']:.3f}")
                else:
                    print("  No hay recomendaciones")
            except Exception as e:
                print(f"  Error: {e}")
        
    finally:
        spark.stop()


def example_with_context():
    """Ejemplo: recomendaciones con contexto"""
    print("\n" + "=" * 60)
    print("EJEMPLO 3: Recomendaciones con Contexto")
    print("=" * 60)
    
    spark = create_spark_session("ExampleContext")
    
    try:
        # Cargar datasets
        context_df, users_events_df = load_datasets(spark)
        
        if users_events_df is None:
            print("⚠ Dataset de usuarios no encontrado.")
            return
        
        if context_df is None:
            print("⚠ Dataset de contexto no encontrado.")
            print("  Continuando sin contexto...")
        
        # Preparar datos
        df_prepared = prepare_recommendation_data(users_events_df)
        
        # Construir matriz
        cf_engine = CollaborativeFiltering(spark)
        matrix_df = cf_engine.build_matrix(df_prepared)
        
        # Obtener usuario de ejemplo
        sample_user = matrix_df.select("username").distinct().first()["username"]
        print(f"\nGenerando recomendaciones con contexto para: {sample_user}")
        
        # Generar recomendaciones con contexto
        if context_df is not None:
            recommendations = cf_engine.recommend_with_context(
                user_id=sample_user,
                context_df=context_df,
                method="pearson",
                top_n=5
            )
            
            print(f"\n✓ {len(recommendations)} recomendaciones con contexto:")
            for i, rec in enumerate(recommendations, 1):
                print(f"\n  {i}. Item: {rec['item_id']}")
                print(f"     Score: {rec['score']:.3f}")
                print(f"     Clima: {rec.get('has_weather_data', False)}")
                print(f"     Sísmico: {rec.get('has_seismic_data', False)}")
                print(f"     Climático: {rec.get('has_climate_data', False)}")
                print(f"     Sentimiento: {rec.get('sentiment_avg', 0.0):.2f}")
        else:
            # Sin contexto
            recommendations = cf_engine.recommend(
                user_id=sample_user,
                method="pearson",
                top_n=5
            )
            
            print(f"\n✓ {len(recommendations)} recomendaciones (sin contexto):")
            for i, rec in enumerate(recommendations, 1):
                print(f"  {i}. Item: {rec['item_id']}, Score: {rec['score']:.3f}")
        
    finally:
        spark.stop()


def example_similarity_computation():
    """Ejemplo: calcular similitud entre usuarios"""
    print("\n" + "=" * 60)
    print("EJEMPLO 4: Cálculo de Similitud")
    print("=" * 60)
    
    spark = create_spark_session("ExampleSimilarity")
    
    try:
        # Cargar y preparar datos
        _, users_events_df = load_datasets(spark)
        
        if users_events_df is None:
            print("⚠ Dataset no encontrado.")
            return
        
        df_prepared = prepare_recommendation_data(users_events_df)
        
        # Construir matriz
        cf_engine = CollaborativeFiltering(spark)
        matrix_df = cf_engine.build_matrix(df_prepared)
        
        # Obtener dos usuarios de ejemplo
        users = [row["username"] for row in 
                matrix_df.select("username").distinct().limit(2).collect()]
        
        if len(users) < 2:
            print("⚠ Se necesitan al menos 2 usuarios")
            return
        
        userA, userB = users[0], users[1]
        print(f"\nCalculando similitud entre:")
        print(f"  Usuario A: {userA}")
        print(f"  Usuario B: {userB}")
        
        # Calcular similitud con diferentes métodos
        methods = ["pearson", "cosine", "euclidean", "manhattan"]
        
        for method in methods:
            try:
                similarity = cf_engine.compute_similarity(userA, userB, method)
                print(f"\n  {method.upper()}: {similarity:.4f}")
            except Exception as e:
                print(f"\n  {method.upper()}: Error - {e}")
        
    finally:
        spark.stop()


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("EJEMPLOS: MOTOR DE RECOMENDACIÓN")
    print("=" * 60)
    
    # Verificar que existen los datasets
    context_path = "data/processed/context_dataset_spark.parquet"
    users_path = "data/processed/spark_users_events.parquet"
    
    if not os.path.exists(users_path):
        print("\n⚠ ADVERTENCIA:")
        print(f"  Dataset no encontrado: {users_path}")
        print("  Ejecutar primero: python spark_users_events_pipeline.py")
        print("\n  Continuando con ejemplos (pueden fallar)...")
    
    # Ejemplo 1: Recomendación básica
    try:
        example_basic_recommendation()
    except Exception as e:
        print(f"\nError en ejemplo 1: {e}")
    
    # Ejemplo 2: Comparar métodos
    try:
        example_compare_methods()
    except Exception as e:
        print(f"\nError en ejemplo 2: {e}")
    
    # Ejemplo 3: Con contexto
    try:
        example_with_context()
    except Exception as e:
        print(f"\nError en ejemplo 3: {e}")
    
    # Ejemplo 4: Similitud
    try:
        example_similarity_computation()
    except Exception as e:
        print(f"\nError en ejemplo 4: {e}")
    
    print("\n" + "=" * 60)
    print("EJEMPLOS COMPLETADOS")
    print("=" * 60)

