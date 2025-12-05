"""
Script para configurar Spark en Windows
========================================
Soluciona problemas comunes de Spark en Windows relacionados con Hadoop/winutils.
"""

import os
import platform

def configure_spark_windows():
    """Configura variables de entorno para Spark en Windows."""
    
    if platform.system() != "Windows":
        print("Este script es solo para Windows.")
        return
    
    print("=" * 80)
    print("CONFIGURANDO SPARK PARA WINDOWS")
    print("=" * 80)
    
    # Variables de entorno recomendadas para Windows
    env_vars = {
        "SPARK_LOCAL_IP": "127.0.0.1",
        "SPARK_PUBLIC_DNS": "localhost",
    }
    
    print("\nVariables de entorno recomendadas:")
    for key, value in env_vars.items():
        current = os.environ.get(key, "No configurada")
        print(f"  {key}: {current}")
        if current == "No configurada":
            os.environ[key] = value
            print(f"    ✓ Configurada a: {value}")
    
    # Verificar Java
    print("\nVerificando Java...")
    java_home = os.environ.get("JAVA_HOME", "No configurada")
    print(f"  JAVA_HOME: {java_home}")
    
    if java_home == "No configurada":
        print("  ⚠ JAVA_HOME no está configurada")
        print("  Spark puede funcionar, pero se recomienda configurar JAVA_HOME")
    
    print("\n" + "=" * 80)
    print("CONFIGURACIÓN COMPLETADA")
    print("=" * 80)
    print("\nNotas:")
    print("  - Los warnings de winutils son normales en Windows y pueden ignorarse")
    print("  - Spark funcionará correctamente sin winutils para operaciones básicas")
    print("  - Si necesitas Hadoop completo, descarga winutils.exe")
    print("\nPara más información:")
    print("  https://cwiki.apache.org/confluence/display/HADOOP2/WindowsProblems")


if __name__ == "__main__":
    configure_spark_windows()

