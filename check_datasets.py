"""
Script para verificar datasets y guiar al usuario
==================================================
Verifica qué datasets existen y qué pipelines ejecutar.
"""

import os
import sys

def check_datasets():
    """Verifica qué datasets existen."""
    
    print("=" * 80)
    print("VERIFICACIÓN DE DATASETS")
    print("=" * 80)
    
    datasets = {
        "context_dataset_spark.parquet": {
            "path": "data/processed/context_dataset_spark.parquet",
            "pipeline": "spark_data_pipeline.py",
            "description": "Dataset de contexto (GeoNames, INAIGEM, IGP, APIs)"
        },
        "spark_users_events.parquet": {
            "path": "data/processed/spark_users_events.parquet",
            "pipeline": "spark_users_events_pipeline.py",
            "description": "Dataset de usuarios, comentarios y eventos"
        }
    }
    
    print("\nEstado de los datasets:\n")
    
    all_exist = True
    for name, info in datasets.items():
        exists = os.path.exists(info["path"])
        status = "[OK]" if exists else "[FALTA]"
        print(f"{status} {name}")
        print(f"   Ubicación: {info['path']}")
        print(f"   Descripción: {info['description']}")
        
        if exists:
            try:
                size = os.path.getsize(info["path"])
                if os.path.isdir(info["path"]):
                    print(f"   Estado: Directorio encontrado")
                else:
                    print(f"   Tamaño: {size / (1024*1024):.2f} MB")
            except:
                print(f"   Estado: Existe (no se pudo leer tamaño)")
        else:
            print(f"   [ADVERTENCIA] No encontrado - Ejecutar: python {info['pipeline']}")
            all_exist = False
        print()
    
    print("=" * 80)
    
    if all_exist:
        print("[OK] Todos los datasets estan disponibles")
        print("\nPuedes ejecutar el motor de recomendación:")
        print("  python spark_recommendation_engine.py")
    else:
        print("[ADVERTENCIA] Faltan algunos datasets")
        print("\nOrden recomendado de ejecución:")
        print("\n1. Generar dataset de contexto:")
        print("   python spark_data_pipeline.py")
        print("\n2. Generar dataset de usuarios/eventos:")
        print("   python spark_users_events_pipeline.py")
        print("\n3. Ejecutar motor de recomendación:")
        print("   python spark_recommendation_engine.py")
    
    print("\n" + "=" * 80)


if __name__ == "__main__":
    check_datasets()

