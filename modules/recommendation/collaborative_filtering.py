"""
Collaborative Filtering para Recomendación Turística
====================================================
Implementa técnicas de Collaborative Filtering basadas en:
- Manhattan Distance
- Euclidean Distance
- Pearson Correlation
- Cosine Similarity

Basado en Chapter 2 – Collaborative Filtering
"""

import numpy as np
from pyspark.sql import SparkSession, DataFrame
from pyspark.sql.functions import col, lit, when, sum as spark_sum, count, avg, collect_list, udf, explode
from pyspark.sql.types import DoubleType, StringType, ArrayType, StructType, StructField
from typing import Dict, List, Tuple, Optional, Any
import math


class CollaborativeFiltering:
    """
    Motor de recomendación basado en Collaborative Filtering.
    """
    
    def __init__(self, spark: SparkSession):
        """
        Inicializa el motor de recomendación.
        
        Args:
            spark: Sesión de Spark
        """
        self.spark = spark
        self.user_item_matrix = None
        self.user_ids = None
        self.item_ids = None
    
    def build_matrix(self, df: DataFrame, user_col: str = "username", 
                     item_col: str = "id", rating_col: str = "rating") -> DataFrame:
        """
        Construye una matriz usuario-item a partir de un DataFrame.
        
        Args:
            df: DataFrame con datos de usuarios, items y ratings
            user_col: Nombre de la columna de usuario
            item_col: Nombre de la columna de item
            rating_col: Nombre de la columna de rating
        
        Returns:
            DataFrame con matriz usuario-item
        """
        print("Construyendo matriz usuario-item...")
        
        # Filtrar registros con rating válido
        df_ratings = df.filter(
            col(user_col).isNotNull() & 
            col(item_col).isNotNull() & 
            col(rating_col).isNotNull()
        )
        
        # Si no hay rating, usar score o sentiment_score como proxy
        if df_ratings.count() == 0:
            print("  No se encontraron ratings, usando score/sentiment como proxy...")
            df_ratings = df.filter(
                col(user_col).isNotNull() & 
                col(item_col).isNotNull()
            )
            
            # Crear rating compuesto
            df_ratings = df_ratings.withColumn(
                "composite_rating",
                when(col("rating").isNotNull(), col("rating"))
                .when(col("score").isNotNull(), col("score") / 10.0)  # Normalizar score
                .when(col("sentiment_score").isNotNull(), 
                      (col("sentiment_score") + 1) * 2.5)  # Convertir -1,1 a 0,5
                .otherwise(3.0)  # Rating neutral por defecto
            )
            rating_col = "composite_rating"
        
        # Agregar ratings por usuario-item (promedio si hay múltiples)
        df_matrix = df_ratings.groupBy(user_col, item_col).agg(
            avg(col(rating_col)).alias("rating"),
            count("*").alias("interaction_count")
        )
        
        # Obtener listas únicas de usuarios e items
        self.user_ids = [row[user_col] for row in df_matrix.select(user_col).distinct().collect()]
        self.item_ids = [row[item_col] for row in df_matrix.select(item_col).distinct().collect()]
        
        print(f"  ✓ Matriz construida: {len(self.user_ids)} usuarios, {len(self.item_ids)} items")
        
        self.user_item_matrix = df_matrix
        return df_matrix
    
    def _get_user_ratings(self, user_id: str, user_col: str = "username", 
                         item_col: str = "id") -> Dict[str, float]:
        """
        Obtiene ratings de un usuario específico.
        
        Args:
            user_id: ID del usuario
            user_col: Nombre de la columna de usuario
            item_col: Nombre de la columna de item
        
        Returns:
            Diccionario {item_id: rating}
        """
        if self.user_item_matrix is None:
            return {}
        
        user_ratings = self.user_item_matrix.filter(
            col(user_col) == user_id
        ).select(item_col, "rating").collect()
        
        return {row[item_col]: float(row["rating"]) for row in user_ratings}
    
    def _get_common_items(self, userA_ratings: Dict[str, float], 
                          userB_ratings: Dict[str, float]) -> Tuple[List[float], List[float]]:
        """
        Obtiene ratings de items comunes entre dos usuarios.
        
        Args:
            userA_ratings: Ratings del usuario A
            userB_ratings: Ratings del usuario B
        
        Returns:
            Tupla (ratings_A, ratings_B) para items comunes
        """
        common_items = set(userA_ratings.keys()) & set(userB_ratings.keys())
        
        if len(common_items) == 0:
            return ([], [])
        
        ratings_A = [userA_ratings[item] for item in common_items]
        ratings_B = [userB_ratings[item] for item in common_items]
        
        return (ratings_A, ratings_B)
    
    def compute_similarity(self, userA: str, userB: str, 
                          method: str = "pearson",
                          user_col: str = "username",
                          item_col: str = "id") -> float:
        """
        Calcula la similitud entre dos usuarios usando el método especificado.
        
        Métodos disponibles:
        - "manhattan": Manhattan Distance
        - "euclidean": Euclidean Distance
        - "pearson": Pearson Correlation
        - "cosine": Cosine Similarity
        
        Args:
            userA: ID del usuario A
            userB: ID del usuario B
            method: Método de similitud a usar
            user_col: Nombre de la columna de usuario
            item_col: Nombre de la columna de item
        
        Returns:
            Score de similitud (mayor = más similar)
        """
        userA_ratings = self._get_user_ratings(userA, user_col, item_col)
        userB_ratings = self._get_user_ratings(userB, user_col, item_col)
        
        ratings_A, ratings_B = self._get_common_items(userA_ratings, userB_ratings)
        
        if len(ratings_A) == 0:
            return 0.0
        
        if method.lower() == "manhattan":
            return self._manhattan_distance(ratings_A, ratings_B)
        elif method.lower() == "euclidean":
            return self._euclidean_distance(ratings_A, ratings_B)
        elif method.lower() == "pearson":
            return self._pearson_correlation(ratings_A, ratings_B)
        elif method.lower() == "cosine":
            return self._cosine_similarity(ratings_A, ratings_B)
        else:
            raise ValueError(f"Método no soportado: {method}")
    
    def _manhattan_distance(self, ratings_A: List[float], ratings_B: List[float]) -> float:
        """
        Calcula la distancia Manhattan entre dos vectores de ratings.
        Basado en: |x1-y1| + |x2-y2| + ... + |xn-yn|
        
        Convertido a similitud: 1 / (1 + distance)
        
        Args:
            ratings_A: Ratings del usuario A
            ratings_B: Ratings del usuario B
        
        Returns:
            Similitud basada en distancia Manhattan (0-1)
        """
        if len(ratings_A) != len(ratings_B):
            return 0.0
        
        distance = sum(abs(a - b) for a, b in zip(ratings_A, ratings_B))
        
        # Convertir distancia a similitud (mayor distancia = menor similitud)
        # Usar 1 / (1 + distance) para normalizar entre 0 y 1
        similarity = 1.0 / (1.0 + distance)
        
        return similarity
    
    def _euclidean_distance(self, ratings_A: List[float], ratings_B: List[float]) -> float:
        """
        Calcula la distancia Euclidiana entre dos vectores de ratings.
        Basado en: sqrt((x1-y1)² + (x2-y2)² + ... + (xn-yn)²)
        
        Convertido a similitud: 1 / (1 + distance)
        
        Args:
            ratings_A: Ratings del usuario A
            ratings_B: Ratings del usuario B
        
        Returns:
            Similitud basada en distancia Euclidiana (0-1)
        """
        if len(ratings_A) != len(ratings_B):
            return 0.0
        
        squared_diff = sum((a - b) ** 2 for a, b in zip(ratings_A, ratings_B))
        distance = math.sqrt(squared_diff)
        
        # Convertir distancia a similitud
        similarity = 1.0 / (1.0 + distance)
        
        return similarity
    
    def _pearson_correlation(self, ratings_A: List[float], ratings_B: List[float]) -> float:
        """
        Calcula la correlación de Pearson entre dos vectores de ratings.
        Basado en: cov(X,Y) / (std(X) * std(Y))
        
        Args:
            ratings_A: Ratings del usuario A
            ratings_B: Ratings del usuario B
        
        Returns:
            Correlación de Pearson (-1 a 1, normalizado a 0-1)
        """
        if len(ratings_A) != len(ratings_B) or len(ratings_A) < 2:
            return 0.0
        
        n = len(ratings_A)
        
        # Calcular medias
        mean_A = sum(ratings_A) / n
        mean_B = sum(ratings_B) / n
        
        # Calcular numerador: sum((x - mean_x) * (y - mean_y))
        numerator = sum((ratings_A[i] - mean_A) * (ratings_B[i] - mean_B) 
                        for i in range(n))
        
        # Calcular denominador: sqrt(sum((x - mean_x)²) * sum((y - mean_y)²))
        sum_sq_diff_A = sum((x - mean_A) ** 2 for x in ratings_A)
        sum_sq_diff_B = sum((y - mean_B) ** 2 for y in ratings_B)
        
        denominator = math.sqrt(sum_sq_diff_A * sum_sq_diff_B)
        
        if denominator == 0:
            return 0.0
        
        correlation = numerator / denominator
        
        # Normalizar de [-1, 1] a [0, 1] para consistencia
        similarity = (correlation + 1) / 2.0
        
        return similarity
    
    def _cosine_similarity(self, ratings_A: List[float], ratings_B: List[float]) -> float:
        """
        Calcula la similitud del coseno entre dos vectores de ratings.
        Basado en: (A · B) / (||A|| * ||B||)
        
        Args:
            ratings_A: Ratings del usuario A
            ratings_B: Ratings del usuario B
        
        Returns:
            Similitud del coseno (0-1)
        """
        if len(ratings_A) != len(ratings_B):
            return 0.0
        
        # Producto punto
        dot_product = sum(a * b for a, b in zip(ratings_A, ratings_B))
        
        # Normas
        norm_A = math.sqrt(sum(a ** 2 for a in ratings_A))
        norm_B = math.sqrt(sum(b ** 2 for b in ratings_B))
        
        if norm_A == 0 or norm_B == 0:
            return 0.0
        
        similarity = dot_product / (norm_A * norm_B)
        
        return similarity
    
    def recommend(self, user_id: str, method: str = "pearson", 
                  top_n: int = 10, min_similarity: float = 0.0,
                  user_col: str = "username",
                  item_col: str = "id") -> List[Dict[str, Any]]:
        """
        Genera recomendaciones para un usuario usando Collaborative Filtering.
        
        Args:
            user_id: ID del usuario
            method: Método de similitud ("manhattan", "euclidean", "pearson", "cosine")
            top_n: Número de recomendaciones a retornar
            min_similarity: Similitud mínima requerida
            user_col: Nombre de la columna de usuario
            item_col: Nombre de la columna de item
        
        Returns:
            Lista de recomendaciones con items y scores
        """
        if self.user_item_matrix is None:
            raise ValueError("Matriz usuario-item no construida. Llamar build_matrix() primero.")
        
        if user_id not in self.user_ids:
            print(f"Usuario {user_id} no encontrado en la matriz")
            return []
        
        user_ratings = self._get_user_ratings(user_id, user_col, item_col)
        user_items = set(user_ratings.keys())
        
        # Calcular similitud con todos los demás usuarios
        similarities = []
        
        for other_user in self.user_ids:
            if other_user == user_id:
                continue
            
            similarity = self.compute_similarity(user_id, other_user, method, user_col, item_col)
            
            if similarity >= min_similarity:
                similarities.append((other_user, similarity))
        
        # Ordenar por similitud
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        # Calcular scores de items ponderados por similitud
        item_scores = {}
        
        for other_user, similarity in similarities:
            other_ratings = self._get_user_ratings(other_user, user_col, item_col)
            
            for item_id, rating in other_ratings.items():
                # Solo considerar items que el usuario no ha visto
                if item_id not in user_items:
                    if item_id not in item_scores:
                        item_scores[item_id] = []
                    
                    # Ponderar rating por similitud
                    item_scores[item_id].append(rating * similarity)
        
        # Calcular score promedio ponderado para cada item
        recommendations = []
        
        for item_id, scores in item_scores.items():
            if len(scores) > 0:
                avg_score = sum(scores) / len(scores)
                recommendations.append({
                    'item_id': item_id,
                    'score': avg_score,
                    'num_similar_users': len(scores)
                })
        
        # Ordenar por score y retornar top N
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        
        return recommendations[:top_n]
    
    def recommend_with_context(self, user_id: str, context_df: DataFrame,
                              method: str = "pearson", top_n: int = 10) -> List[Dict[str, Any]]:
        """
        Genera recomendaciones considerando contexto (clima, sismos, etc.).
        
        Args:
            user_id: ID del usuario
            context_df: DataFrame con datos de contexto
            method: Método de similitud
            top_n: Número de recomendaciones
        
        Returns:
            Lista de recomendaciones con contexto
        """
        # Obtener recomendaciones base
        base_recommendations = self.recommend(user_id, method=method, top_n=top_n * 2)
        
        # Enriquecer con contexto
        enriched_recommendations = []
        
        for rec in base_recommendations:
            item_id = rec['item_id']
            
            # Buscar contexto del item
            item_context = context_df.filter(col("id") == item_id).collect()
            
            context_info = {}
            if item_context:
                context_row = item_context[0]
                context_info = {
                    'has_weather_data': context_row.get('weather_data') is not None,
                    'has_seismic_data': context_row.get('data_source') == 'igp',
                    'has_climate_data': context_row.get('data_source') == 'inaigem',
                    'sentiment_avg': context_row.get('sentiment_score', 0.0),
                    'latitude': context_row.get('latitude'),
                    'longitude': context_row.get('longitude')
                }
            
            enriched_rec = {
                **rec,
                **context_info
            }
            
            enriched_recommendations.append(enriched_rec)
        
        # Ordenar y retornar top N
        enriched_recommendations.sort(key=lambda x: x['score'], reverse=True)
        
        return enriched_recommendations[:top_n]

