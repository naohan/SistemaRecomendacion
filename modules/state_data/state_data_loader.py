"""
Cargador de Datos del Estado
============================
Carga y procesa datasets oficiales del Estado:
- IGP: Eventos sísmicos del volcán Misti
- INAIGEM: Datos climáticos de Palcacocha
"""

from pyspark.sql import SparkSession, DataFrame
from pyspark.sql.functions import col, lit, when, to_timestamp, to_date, round as spark_round
from pyspark.sql.types import DoubleType, TimestampType, StringType, IntegerType
from typing import Optional
from datetime import datetime
import os


def load_igp_events_spark(spark: SparkSession, file_path: str) -> DataFrame:
    """
    Carga eventos sísmicos del IGP (volcán Misti).
    
    Args:
        spark: Sesión de Spark
        file_path: Ruta al archivo CSV del IGP
    
    Returns:
        DataFrame con eventos sísmicos
    """
    print(f"Cargando eventos IGP desde {file_path}...")
    
    try:
        # Leer CSV
        df = spark.read \
            .option("header", True) \
            .option("inferSchema", True) \
            .option("nullValue", "NULL") \
            .option("emptyValue", "") \
            .csv(file_path)
        
        # Normalizar nombres de columnas
        for col_name in df.columns:
            df = df.withColumnRenamed(col_name, col_name.lower().replace(" ", "_"))
        
        # Buscar columnas de coordenadas
        lat_cols = [c for c in df.columns if "lat" in c.lower() or "latitude" in c.lower()]
        lon_cols = [c for c in df.columns if "lon" in c.lower() or "longitude" in c.lower() or "lng" in c.lower()]
        
        if lat_cols and lon_cols:
            df = df \
                .withColumnRenamed(lat_cols[0], "latitude") \
                .withColumnRenamed(lon_cols[0], "longitude") \
                .withColumn("latitude", col("latitude").cast(DoubleType())) \
                .withColumn("longitude", col("longitude").cast(DoubleType()))
        else:
            # Coordenadas del volcán Misti por defecto
            df = df \
                .withColumn("latitude", lit(-16.2944).cast(DoubleType())) \
                .withColumn("longitude", lit(-71.4108).cast(DoubleType()))
        
        # Buscar columnas de fecha/hora
        date_cols = [c for c in df.columns if "fecha" in c.lower() or "date" in c.lower() or "time" in c.lower()]
        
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
        
        # Agregar metadatos
        df_clean = df \
            .withColumn("data_source", lit("igp")) \
            .withColumn("event_type", lit("seismic")) \
            .withColumn("loaded_at", lit(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))) \
            .withColumn("lat_rounded", spark_round(col("latitude"), 4)) \
            .withColumn("lon_rounded", spark_round(col("longitude"), 4))
        
        print(f"IGP eventos cargados: {df_clean.count()} registros")
        return df_clean
        
    except Exception as e:
        print(f"Error cargando IGP: {e}")
        # Retornar DataFrame vacío con esquema
        schema = spark.sparkContext.emptyRDD().toDF().schema
        return spark.createDataFrame([], schema)


def load_inaigem_climate_spark(spark: SparkSession, file_path: str) -> DataFrame:
    """
    Carga datos climáticos de INAIGEM (Palcacocha).
    
    Args:
        spark: Sesión de Spark
        file_path: Ruta al archivo CSV de INAIGEM
    
    Returns:
        DataFrame con datos climáticos
    """
    print(f"Cargando datos INAIGEM desde {file_path}...")
    
    try:
        # Leer CSV
        df = spark.read \
            .option("header", True) \
            .option("inferSchema", True) \
            .option("nullValue", "NULL") \
            .option("emptyValue", "") \
            .csv(file_path)
        
        # Normalizar nombres de columnas
        for col_name in df.columns:
            df = df.withColumnRenamed(col_name, col_name.lower().replace(" ", "_"))
        
        # Buscar columnas de coordenadas
        lat_cols = [c for c in df.columns if "lat" in c.lower() or "latitude" in c.lower()]
        lon_cols = [c for c in df.columns if "lon" in c.lower() or "longitude" in c.lower() or "lng" in c.lower()]
        
        if lat_cols and lon_cols:
            df = df \
                .withColumnRenamed(lat_cols[0], "latitude") \
                .withColumnRenamed(lon_cols[0], "longitude") \
                .withColumn("latitude", col("latitude").cast(DoubleType())) \
                .withColumn("longitude", col("longitude").cast(DoubleType()))
        else:
            # Coordenadas de Palcacocha por defecto
            df = df \
                .withColumn("latitude", lit(-9.3833).cast(DoubleType())) \
                .withColumn("longitude", lit(-77.6167).cast(DoubleType()))
        
        # Buscar columnas de fecha
        date_cols = [c for c in df.columns if "fecha" in c.lower() or "date" in c.lower() or "time" in c.lower()]
        
        if date_cols:
            try:
                df = df.withColumn("measurement_date", 
                                  to_timestamp(col(date_cols[0]), "yyyy-MM-dd HH:mm:ss"))
            except:
                try:
                    df = df.withColumn("measurement_date",
                                      to_date(col(date_cols[0]), "yyyy-MM-dd"))
                except:
                    df = df.withColumn("measurement_date", lit(None).cast(TimestampType()))
        else:
            df = df.withColumn("measurement_date", lit(None).cast(TimestampType()))
        
        # Agregar metadatos
        df_clean = df \
            .withColumn("data_source", lit("inaigem")) \
            .withColumn("data_type", lit("climate")) \
            .withColumn("loaded_at", lit(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))) \
            .withColumn("lat_rounded", spark_round(col("latitude"), 4)) \
            .withColumn("lon_rounded", spark_round(col("longitude"), 4))
        
        print(f"INAIGEM datos cargados: {df_clean.count()} registros")
        return df_clean
        
    except Exception as e:
        print(f"Error cargando INAIGEM: {e}")
        # Retornar DataFrame vacío
        schema = spark.sparkContext.emptyRDD().toDF().schema
        return spark.createDataFrame([], schema)



