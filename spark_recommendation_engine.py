"""
Motor de Recomendación Turística con Collaborative Filtering
=============================================================
Sistema completo de recomendación que integra:
- Collaborative Filtering (Manhattan, Euclidean, Pearson, Cosine)
- Datos de contexto (clima, sismos, reseñas)
- Datasets de usuarios y eventos
"""

import os
import sys
from typing import List, Dict, Any, Optional, Tuple
import platform

# Agregar módulos al path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from pyspark.sql import SparkSession, DataFrame
from pyspark.sql.functions import col, lit, when, coalesce, avg, count

# Importar configuración de Spark
from spark_data_pipeline import create_spark_session

# Importar Collaborative Filtering
from modules.recommendation.collaborative_filtering import CollaborativeFiltering


def load_datasets(spark: SparkSession) -> Tuple[Optional[DataFrame], Optional[DataFrame]]:
    """
    Carga los datasets necesarios para el motor de recomendación.
    
    Args:
        spark: Sesión de Spark
    
    Returns:
        Tupla (context_df, users_events_df)
    """
    print("=" * 80)
    print("CARGANDO DATASETS")
    print("=" * 80)
    
    # Cargar dataset de contexto
    context_path = "data/processed/context_dataset_spark.parquet"
    context_df = None
    
    if os.path.exists(context_path):
        print(f"\n[1/2] Cargando dataset de contexto desde {context_path}...")
        try:
            # Intentar cargar con configuración específica para Windows
            context_df = spark.read.parquet(context_path)
            print(f"  ✓ {context_df.count()} registros cargados")
        except Exception as e:
            error_msg = str(e)
            if "UnsatisfiedLinkError" in error_msg or "winutils" in error_msg.lower() or "NativeIO" in error_msg:
                print(f"  ⚠ Error de Hadoop en Windows (puede ignorarse)")
                print(f"  Intentando método alternativo...")
                try:
                    import pandas as pd
                    # Spark guarda Parquet como directorios, verificar si es directorio
                    if os.path.isdir(context_path):
                        # Leer todos los archivos .parquet del directorio
                        import glob
                        parquet_files = glob.glob(os.path.join(context_path, "*.parquet"))
                        if parquet_files:
                            # Leer y combinar todos los archivos
                            pdfs = [pd.read_parquet(f) for f in parquet_files]
                            pdf = pd.concat(pdfs, ignore_index=True) if len(pdfs) > 1 else pdfs[0]
                            context_df = spark.createDataFrame(pdf)
                            print(f"  ✓ {context_df.count()} registros cargados (método alternativo)")
                        else:
                            print(f"  ⚠ No se encontraron archivos .parquet en el directorio")
                            print(f"  Continuando sin datos de contexto...")
                    else:
                        # Es un archivo único
                        pdf = pd.read_parquet(context_path)
                        context_df = spark.createDataFrame(pdf)
                        print(f"  ✓ {context_df.count()} registros cargados (método alternativo)")
                except ImportError:
                    print(f"  ⚠ pandas/pyarrow no disponible para método alternativo")
                    print(f"  Continuando sin datos de contexto...")
                except Exception as e2:
                    print(f"  ✗ Error en método alternativo: {e2}")
                    print(f"  Continuando sin datos de contexto...")
            else:
                print(f"  ✗ Error cargando contexto: {e}")
                print(f"  Continuando sin datos de contexto...")
    else:
        print(f"\n[1/2] Dataset de contexto no encontrado en {context_path}")
        print("  Continuando sin datos de contexto...")
    
    # Cargar dataset de usuarios y eventos
    users_events_path = "data/processed/spark_users_events.parquet"
    users_events_df = None
    
    if os.path.exists(users_events_path):
        print(f"\n[2/2] Cargando dataset de usuarios/eventos desde {users_events_path}...")
        try:
            users_events_df = spark.read.parquet(users_events_path)
            print(f"  ✓ {users_events_df.count()} registros cargados")
        except Exception as e:
            error_msg = str(e)
            error_msg = str(e)
            if "UnsatisfiedLinkError" in error_msg or "winutils" in error_msg.lower() or "NativeIO" in error_msg:
                print(f"  ⚠ Error de Hadoop en Windows (puede ignorarse)")
                print(f"  Intentando método alternativo...")
                try:
                    # Intentar con pandas
                    import pandas as pd
                    # Verificar si es directorio o archivo
                    if os.path.isdir(users_events_path):
                        import glob
                        parquet_files = glob.glob(os.path.join(users_events_path, "*.parquet"))
                        if parquet_files:
                            pdf = pd.read_parquet(parquet_files[0])
                            users_events_df = spark.createDataFrame(pdf)
                            print(f"  ✓ {users_events_df.count()} registros cargados (método alternativo - muestra)")
                        else:
                            print(f"  ⚠ Directorio Parquet vacío")
                    else:
                        pdf = pd.read_parquet(users_events_path)
                        users_events_df = spark.createDataFrame(pdf)
                        print(f"  ✓ {users_events_df.count()} registros cargados (método alternativo)")
                except ImportError:
                    print(f"  ⚠ pandas/pyarrow no disponible")
                except Exception as e2:
                    print(f"  ✗ Error en método alternativo: {e2}")
            else:
                print(f"  ✗ Error cargando usuarios/eventos: {e}")
    else:
        print(f"\n[2/2] Dataset de usuarios/eventos no encontrado en {users_events_path}")
        print("  ⚠ Se requiere al menos uno de los datasets para generar recomendaciones")
    
    return context_df, users_events_df


def prepare_recommendation_data(df: DataFrame) -> DataFrame:
    """
    Prepara datos para el motor de recomendación.
    
    Args:
        df: DataFrame con datos de usuarios y eventos
    
    Returns:
        DataFrame preparado con ratings
    """
    print("\nPreparando datos para recomendación...")
    
    # Crear rating compuesto
    df_prepared = df.withColumn(
        "rating",
        when(col("rating").isNotNull(), col("rating"))
        .when(col("score").isNotNull() & (col("score") > 0), 
              (col("score") / col("score").max()) * 5.0)  # Normalizar a 0-5
        .when(col("sentiment_score").isNotNull(), 
              ((col("sentiment_score") + 1) / 2) * 5.0)  # Convertir -1,1 a 0,5
        .otherwise(3.0)  # Rating neutral
    )
    
    # Filtrar registros válidos
    df_prepared = df_prepared.filter(
        col("username").isNotNull() & 
        col("id").isNotNull() &
        col("rating").isNotNull()
    )
    
    # Agregar por usuario-item (promedio de ratings)
    df_prepared = df_prepared.groupBy("username", "id").agg(
        avg("rating").alias("rating"),
        count("*").alias("interaction_count"),
        avg("sentiment_score").alias("avg_sentiment")
    )
    
    print(f"  ✓ {df_prepared.count()} interacciones usuario-item preparadas")
    
    return df_prepared


def generate_recommendations(
    cf_engine: CollaborativeFiltering,
    user_id: str,
    method: str = "pearson",
    top_n: int = 10,
    context_df: Optional[DataFrame] = None
) -> List[Dict[str, Any]]:
    """
    Genera recomendaciones para un usuario.
    
    Args:
        cf_engine: Motor de Collaborative Filtering
        user_id: ID del usuario
        method: Método de similitud
        top_n: Número de recomendaciones
        context_df: DataFrame con datos de contexto (opcional)
    
    Returns:
        Lista de recomendaciones
    """
    print(f"\nGenerando recomendaciones para usuario: {user_id}")
    print(f"  Método: {method}")
    print(f"  Top N: {top_n}")
    
    if context_df is not None:
        recommendations = cf_engine.recommend_with_context(
            user_id, context_df, method=method, top_n=top_n
        )
    else:
        recommendations = cf_engine.recommend(
            user_id, method=method, top_n=top_n
        )
    
    print(f"  ✓ {len(recommendations)} recomendaciones generadas")
    
    return recommendations


def save_recommendations_to_csv(
    spark: SparkSession,
    recommendations: List[Dict[str, Any]],
    output_path: str = "data/final/spark_recommendation_output.csv"
) -> None:
    """
    Guarda recomendaciones en archivo CSV.
    
    Args:
        spark: Sesión de Spark
        recommendations: Lista de recomendaciones
        output_path: Ruta del archivo de salida
    """
    if not recommendations:
        print("  ⚠ No hay recomendaciones para guardar")
        return
    
    print(f"\nGuardando recomendaciones en {output_path}...")
    
    # Crear DataFrame y guardar
    df_recs = spark.createDataFrame(recommendations)
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Guardar como CSV (Spark crea directorio con archivos)
    temp_dir = output_path.replace('.csv', '_temp')
    df_recs.coalesce(1).write \
        .mode("overwrite") \
        .option("header", True) \
        .option("delimiter", ",") \
        .csv(temp_dir)
    
    # Combinar archivos CSV en uno solo (usando Spark)
    import glob
    
    csv_files = glob.glob(os.path.join(temp_dir, "part-*.csv"))
    
    if csv_files:
        # Leer todos los archivos CSV y combinarlos
        combined_df = spark.read.option("header", True).csv(temp_dir)
        
        # Guardar como un solo archivo CSV
        combined_df.coalesce(1).write \
            .mode("overwrite") \
            .option("header", True) \
            .option("delimiter", ",") \
            .csv(output_path.replace('.csv', '_final'))
        
        # Mover archivo único
        final_files = glob.glob(os.path.join(output_path.replace('.csv', '_final'), "part-*.csv"))
        if final_files:
            import shutil
            shutil.move(final_files[0], output_path)
            shutil.rmtree(output_path.replace('.csv', '_final'))
        
        # Limpiar directorio temporal
        import shutil
        shutil.rmtree(temp_dir)
        
        count = combined_df.count()
        print(f"  ✓ Recomendaciones guardadas en {output_path}")
        print(f"    Total: {count} recomendaciones")
    else:
        print(f"  ✗ No se encontraron archivos CSV en {temp_dir}")


def compare_methods(
    cf_engine: CollaborativeFiltering,
    user_id: str,
    methods: List[str] = ["manhattan", "euclidean", "pearson", "cosine"],
    top_n: int = 5
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Compara diferentes métodos de similitud para un usuario.
    
    Args:
        cf_engine: Motor de Collaborative Filtering
        user_id: ID del usuario
        methods: Lista de métodos a comparar
        top_n: Número de recomendaciones por método
    
    Returns:
        Diccionario con recomendaciones por método
    """
    print(f"\nComparando métodos de similitud para usuario: {user_id}")
    
    results = {}
    
    for method in methods:
        try:
            recommendations = cf_engine.recommend(
                user_id, method=method, top_n=top_n
            )
            results[method] = recommendations
            print(f"  ✓ {method}: {len(recommendations)} recomendaciones")
        except Exception as e:
            print(f"  ✗ {method}: Error - {e}")
            results[method] = []
    
    return results


def main():
    """Función principal del motor de recomendación."""
    print("=" * 80)
    print("MOTOR DE RECOMENDACIÓN TURÍSTICA")
    print("Collaborative Filtering con Apache Spark")
    print("=" * 80)
    
    # Configurar para Windows si es necesario
    if platform.system() == "Windows":
        try:
            from fix_windows_spark import configure_spark_windows
            configure_spark_windows()
        except:
            pass  # Continuar aunque falle la configuración
    
    # Crear sesión Spark
    spark = create_spark_session("RecommendationEngine")
    
    try:
        # 1. Cargar datasets
        context_df, users_events_df = load_datasets(spark)
        
        # 2. Preparar datos
        if users_events_df is None:
            print("\n" + "=" * 80)
            print("ERROR: DATASET REQUERIDO NO ENCONTRADO")
            print("=" * 80)
            print("\nNo se encontro el dataset de usuarios/eventos.")
            print("\nPara solucionarlo:")
            print("  1. Ejecutar: python check_datasets.py")
            print("  2. Generar el dataset faltante:")
            print("     python spark_users_events_pipeline.py")
            print("\nO ver SOLUCION_PROBLEMAS_WINDOWS.md para mas detalles.")
            return
        
        print("\n" + "=" * 80)
        print("PREPARANDO DATOS")
        print("=" * 80)
        
        df_prepared = prepare_recommendation_data(users_events_df)
        
        # 3. Construir matriz usuario-item
        print("\n" + "=" * 80)
        print("CONSTRUYENDO MATRIZ USUARIO-ITEM")
        print("=" * 80)
        
        cf_engine = CollaborativeFiltering(spark)
        matrix_df = cf_engine.build_matrix(
            df_prepared,
            user_col="username",
            item_col="id",
            rating_col="rating"
        )
        
        # 4. Generar recomendaciones para usuarios de ejemplo
        print("\n" + "=" * 80)
        print("GENERANDO RECOMENDACIONES")
        print("=" * 80)
        
        # Obtener algunos usuarios para recomendar
        sample_users = [row["username"] for row in 
                       matrix_df.select("username").distinct().limit(5).collect()]
        
        all_recommendations = []
        
        for user_id in sample_users:
            print(f"\n--- Usuario: {user_id} ---")
            
            # Generar con diferentes métodos
            methods_results = compare_methods(
                cf_engine, user_id, 
                methods=["pearson", "cosine", "euclidean"],
                top_n=5
            )
            
            # Usar método Pearson por defecto
            recommendations = methods_results.get("pearson", [])
            
            # Enriquecer con contexto si está disponible
            if context_df is not None:
                recommendations = cf_engine.recommend_with_context(
                    user_id, context_df, method="pearson", top_n=10
                )
            
            # Guardar recomendaciones
            for rec in recommendations:
                rec['user_id'] = user_id
                rec['method'] = 'pearson'
                all_recommendations.append(rec)
        
        # 5. Guardar todas las recomendaciones
        print("\n" + "=" * 80)
        print("GUARDANDO RESULTADOS")
        print("=" * 80)
        
        if all_recommendations:
            output_path = "data/final/spark_recommendation_output.csv"
            save_recommendations_to_csv(spark, all_recommendations, output_path)
        else:
            print("⚠ No se generaron recomendaciones")
        
        print("\n" + "=" * 80)
        print("MOTOR DE RECOMENDACIÓN COMPLETADO")
        print("=" * 80)
        
    except Exception as e:
        print(f"\n❌ Error en el motor de recomendación: {e}")
        import traceback
        traceback.print_exc()
    finally:
        spark.stop()


if __name__ == "__main__":
    main()

