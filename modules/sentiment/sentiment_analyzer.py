"""
Análisis de Sentimientos
========================
Analiza el sentimiento de comentarios y textos usando técnicas simples
y bibliotecas de NLP.
"""

import re
from typing import Dict, Any, List
from pyspark.sql import DataFrame
from pyspark.sql.functions import udf, col, when, lit
from pyspark.sql.types import StringType, DoubleType


# Diccionarios simples de palabras (español e inglés)
POSITIVE_WORDS_ES = {
    'excelente', 'maravilloso', 'fantástico', 'increíble', 'genial',
    'perfecto', 'hermoso', 'bonito', 'agradable', 'divertido',
    'recomendado', 'recomiendo', 'amé', 'me encantó', 'satisfecho',
    'feliz', 'contento', 'impresionante', 'espectacular', 'magnífico'
}

NEGATIVE_WORDS_ES = {
    'terrible', 'horrible', 'malo', 'pésimo', 'decepcionante',
    'desagradable', 'aburrido', 'caro', 'sucio', 'mal servicio',
    'no recomiendo', 'odio', 'disgustado', 'molesto', 'frustrado',
    'pobre', 'lento', 'ruidoso', 'incomodo', 'desordenado'
}

POSITIVE_WORDS_EN = {
    'excellent', 'amazing', 'wonderful', 'fantastic', 'great',
    'perfect', 'beautiful', 'nice', 'enjoyable', 'fun',
    'recommend', 'loved', 'satisfied', 'happy', 'impressive',
    'spectacular', 'magnificent', 'awesome', 'brilliant'
}

NEGATIVE_WORDS_EN = {
    'terrible', 'horrible', 'bad', 'awful', 'disappointing',
    'unpleasant', 'boring', 'expensive', 'dirty', 'poor service',
    "don't recommend", 'hate', 'disgusted', 'annoyed', 'frustrated',
    'poor', 'slow', 'noisy', 'uncomfortable', 'messy'
}


def analyze_sentiment_simple(text: str) -> Dict[str, Any]:
    """
    Análisis simple de sentimiento basado en diccionarios de palabras.
    
    Args:
        text: Texto a analizar
    
    Returns:
        Diccionario con sentimiento y score
    """
    if not text or not isinstance(text, str):
        return {
            'sentiment': 'neutral',
            'sentiment_score': 0.0,
            'confidence': 0.0
        }
    
    text_lower = text.lower()
    
    # Contar palabras positivas y negativas
    positive_count = sum(1 for word in POSITIVE_WORDS_ES.union(POSITIVE_WORDS_EN) if word in text_lower)
    negative_count = sum(1 for word in NEGATIVE_WORDS_ES.union(NEGATIVE_WORDS_EN) if word in text_lower)
    
    # Calcular score (-1 a 1)
    total_words = len(text.split())
    if total_words == 0:
        sentiment_score = 0.0
    else:
        sentiment_score = (positive_count - negative_count) / max(total_words, 1)
        sentiment_score = max(-1.0, min(1.0, sentiment_score))  # Normalizar
    
    # Determinar sentimiento
    if sentiment_score > 0.1:
        sentiment = 'positive'
    elif sentiment_score < -0.1:
        sentiment = 'negative'
    else:
        sentiment = 'neutral'
    
    # Calcular confianza (basada en la diferencia)
    confidence = min(abs(sentiment_score) * 2, 1.0)
    
    return {
        'sentiment': sentiment,
        'sentiment_score': round(sentiment_score, 3),
        'confidence': round(confidence, 3)
    }


def add_sentiment_to_dataframe(df: DataFrame, text_column: str = 'text') -> DataFrame:
    """
    Agrega análisis de sentimiento a un DataFrame Spark.
    
    Args:
        df: DataFrame Spark
        text_column: Nombre de la columna con el texto a analizar
    
    Returns:
        DataFrame con columnas de sentimiento agregadas
    """
    # Definir funciones UDF fuera del scope de la función para mejor serialización
    # Estas funciones deben estar en el nivel del módulo para que Spark las pueda serializar correctamente
    try:
        # Intentar agregar sentimiento usando UDFs
        # Si falla, retornar DataFrame sin sentimiento
        def get_sentiment(text):
            if text is None:
                return 'neutral'
            try:
                result = analyze_sentiment_simple(str(text))
                return result.get('sentiment', 'neutral')
            except:
                return 'neutral'
        
        def get_sentiment_score(text):
            if text is None:
                return 0.0
            try:
                result = analyze_sentiment_simple(str(text))
                return float(result.get('sentiment_score', 0.0))
            except:
                return 0.0
        
        def get_confidence(text):
            if text is None:
                return 0.0
            try:
                result = analyze_sentiment_simple(str(text))
                return float(result.get('confidence', 0.0))
            except:
                return 0.0
        
        sentiment_udf = udf(get_sentiment, StringType())
        score_udf = udf(get_sentiment_score, DoubleType())
        confidence_udf = udf(get_confidence, DoubleType())
        
        # Agregar columnas de sentimiento con manejo de errores
        df_with_sentiment = df \
            .withColumn('sentiment', sentiment_udf(col(text_column))) \
            .withColumn('sentiment_score', score_udf(col(text_column))) \
            .withColumn('sentiment_confidence', confidence_udf(col(text_column)))
        
        return df_with_sentiment
    except Exception as e:
        # Si falla el análisis de sentimiento, retornar DataFrame sin sentimiento
        print(f"  [WARN] Error en análisis de sentimiento (continuando sin sentimiento): {e}")
        # Agregar columnas vacías para mantener el schema
        df_with_sentiment = df \
            .withColumn('sentiment', when(col(text_column).isNotNull(), 'neutral').otherwise('neutral')) \
            .withColumn('sentiment_score', lit(0.0)) \
            .withColumn('sentiment_confidence', lit(0.0))
        return df_with_sentiment


def analyze_sentiment_batch(texts: List[str]) -> List[Dict[str, Any]]:
    """
    Analiza sentimiento de una lista de textos.
    
    Args:
        texts: Lista de textos
    
    Returns:
        Lista de diccionarios con análisis de sentimiento
    """
    return [analyze_sentiment_simple(text) for text in texts]


