"""
Motor de Recomendación Turística con Collaborative Filtering (PANDAS)
======================================================================
Versión alternativa usando pandas en lugar de Spark.
Lee archivos CSV generados por pandas_users_events_pipeline.py

Implementa:
- Manhattan Distance
- Euclidean Distance
- Pearson Correlation
- Cosine Similarity
"""

import os
import sys
import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from collections import defaultdict
import math

# Configurar encoding UTF-8 para Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except:
        pass


class CollaborativeFilteringPandas:
    """
    Motor de recomendación basado en Collaborative Filtering usando pandas.
    """
    
    def __init__(self):
        """Inicializa el motor de recomendación."""
        self.user_item_matrix = None
        self.user_ids = None
        self.item_ids = None
        self.matrix_df = None
    
    def build_matrix(self, df: pd.DataFrame, 
                    user_col: str = "user_id",
                    item_col: str = "item_id", 
                    rating_col: str = "rating") -> pd.DataFrame:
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
        
        # Filtrar registros válidos
        df_clean = df[[user_col, item_col, rating_col]].copy()
        df_clean = df_clean.dropna(subset=[user_col, item_col])
        
        # Si no hay rating, crear rating compuesto
        if df_clean[rating_col].isna().all():
            print("  No se encontraron ratings, usando score/sentiment como proxy...")
            if 'score' in df.columns:
                df_clean[rating_col] = df['score'] / 10.0 if df['score'].max() > 0 else 3.0
            elif 'sentiment_score' in df.columns:
                df_clean[rating_col] = ((df['sentiment_score'] + 1) / 2) * 5.0
            else:
                df_clean[rating_col] = 3.0  # Rating neutral por defecto
        else:
            df_clean = df_clean.dropna(subset=[rating_col])
        
        # Agregar ratings por usuario-item (promedio si hay múltiples)
        df_matrix = df_clean.groupby([user_col, item_col]).agg({
            rating_col: ['mean', 'count']
        }).reset_index()
        
        df_matrix.columns = [user_col, item_col, 'rating', 'interaction_count']
        
        # Obtener listas únicas
        self.user_ids = df_matrix[user_col].unique().tolist()
        self.item_ids = df_matrix[item_col].unique().tolist()
        
        print(f"  ✓ Matriz construida: {len(self.user_ids)} usuarios, {len(self.item_ids)} items")
        
        self.matrix_df = df_matrix
        return df_matrix
    
    def _get_user_ratings(self, user_id: str, 
                         user_col: str = "user_id",
                         item_col: str = "item_id") -> Dict[str, float]:
        """Obtiene ratings de un usuario específico."""
        if self.matrix_df is None:
            return {}
        
        user_data = self.matrix_df[self.matrix_df[user_col] == user_id]
        return dict(zip(user_data[item_col], user_data['rating']))
    
    def _get_common_items(self, userA_ratings: Dict[str, float], 
                          userB_ratings: Dict[str, float]) -> Tuple[List[float], List[float]]:
        """Obtiene ratings de items comunes entre dos usuarios."""
        common_items = set(userA_ratings.keys()) & set(userB_ratings.keys())
        
        if len(common_items) == 0:
            return ([], [])
        
        ratings_A = [userA_ratings[item] for item in common_items]
        ratings_B = [userB_ratings[item] for item in common_items]
        
        return (ratings_A, ratings_B)
    
    def compute_similarity(self, userA: str, userB: str, 
                          method: str = "pearson",
                          user_col: str = "user_id",
                          item_col: str = "item_id") -> float:
        """
        Calcula la similitud entre dos usuarios.
        
        Métodos: "manhattan", "euclidean", "pearson", "cosine"
        """
        userA_ratings = self._get_user_ratings(userA, user_col, item_col)
        userB_ratings = self._get_user_ratings(userB, user_col, item_col)
        
        if len(userA_ratings) == 0 or len(userB_ratings) == 0:
            return 0.0
        
        ratings_A, ratings_B = self._get_common_items(userA_ratings, userB_ratings)
        
        if len(ratings_A) < 2:
            return 0.0
        
        if method == "manhattan":
            return self._manhattan_similarity(ratings_A, ratings_B)
        elif method == "euclidean":
            return self._euclidean_similarity(ratings_A, ratings_B)
        elif method == "pearson":
            return self._pearson_correlation(ratings_A, ratings_B)
        elif method == "cosine":
            return self._cosine_similarity(ratings_A, ratings_B)
        else:
            raise ValueError(f"Método desconocido: {method}")
    
    def _manhattan_similarity(self, ratings_A: List[float], ratings_B: List[float]) -> float:
        """Manhattan Distance convertida a similitud."""
        distance = sum(abs(a - b) for a, b in zip(ratings_A, ratings_B))
        similarity = 1.0 / (1.0 + distance)
        return similarity
    
    def _euclidean_similarity(self, ratings_A: List[float], ratings_B: List[float]) -> float:
        """Euclidean Distance convertida a similitud."""
        distance = math.sqrt(sum((a - b) ** 2 for a, b in zip(ratings_A, ratings_B)))
        similarity = 1.0 / (1.0 + distance)
        return similarity
    
    def _pearson_correlation(self, ratings_A: List[float], ratings_B: List[float]) -> float:
        """Pearson Correlation normalizada a 0-1."""
        if len(ratings_A) < 2:
            return 0.0
        
        mean_A = np.mean(ratings_A)
        mean_B = np.mean(ratings_B)
        
        numerator = sum((a - mean_A) * (b - mean_B) for a, b in zip(ratings_A, ratings_B))
        denom_A = math.sqrt(sum((a - mean_A) ** 2 for a in ratings_A))
        denom_B = math.sqrt(sum((b - mean_B) ** 2 for b in ratings_B))
        
        if denom_A == 0 or denom_B == 0:
            return 0.0
        
        correlation = numerator / (denom_A * denom_B)
        # Normalizar de [-1, 1] a [0, 1]
        similarity = (correlation + 1) / 2.0
        return max(0.0, min(1.0, similarity))
    
    def _cosine_similarity(self, ratings_A: List[float], ratings_B: List[float]) -> float:
        """Cosine Similarity."""
        dot_product = sum(a * b for a, b in zip(ratings_A, ratings_B))
        norm_A = math.sqrt(sum(a ** 2 for a in ratings_A))
        norm_B = math.sqrt(sum(b ** 2 for b in ratings_B))
        
        if norm_A == 0 or norm_B == 0:
            return 0.0
        
        similarity = dot_product / (norm_A * norm_B)
        return max(0.0, min(1.0, similarity))
    
    def recommend(self, user_id: str, method: str = "pearson", 
                  top_n: int = 10, min_similarity: float = 0.0,
                  user_col: str = "user_id",
                  item_col: str = "item_id") -> List[Dict[str, Any]]:
        """
        Genera recomendaciones para un usuario.
        
        Args:
            user_id: ID del usuario
            method: Método de similitud
            top_n: Número de recomendaciones
            min_similarity: Similitud mínima requerida
            user_col: Nombre de la columna de usuario
            item_col: Nombre de la columna de item
        
        Returns:
            Lista de recomendaciones
        """
        if self.matrix_df is None:
            raise ValueError("Matriz no construida. Llamar build_matrix() primero.")
        
        if user_id not in self.user_ids:
            print(f"Usuario {user_id} no encontrado en la matriz")
            return self._get_popular_items_fallback(top_n, item_col)
        
        user_ratings = self._get_user_ratings(user_id, user_col, item_col)
        user_items = set(user_ratings.keys())
        
        # Si el usuario ya vio todos los items, recomendar los más populares
        all_items = set(self.item_ids)
        unseen_items = all_items - user_items
        
        if len(unseen_items) == 0:
            print(f"  Usuario ya vio todos los items - usando recomendaciones populares")
            return self._get_popular_items_fallback(top_n, item_col, exclude_items=user_items)
        
        # Calcular similitud con todos los demás usuarios
        similarities = []
        
        for other_user in self.user_ids:
            if other_user == user_id:
                continue
            
            similarity = self.compute_similarity(user_id, other_user, method, user_col, item_col)
            
            if similarity >= min_similarity:
                similarities.append((other_user, similarity))
        
        # Si no hay usuarios similares, usar fallback
        if len(similarities) == 0:
            print(f"  No hay usuarios similares - usando recomendaciones populares")
            return self._get_popular_items_fallback(top_n, item_col, exclude_items=user_items)
        
        # Ordenar por similitud
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        # Calcular scores de items ponderados por similitud
        item_scores = defaultdict(float)
        item_weights = defaultdict(float)
        
        for other_user, similarity in similarities:
            other_ratings = self._get_user_ratings(other_user, user_col, item_col)
            
            for item_id, rating in other_ratings.items():
                if item_id not in user_items:  # Solo items no vistos
                    item_scores[item_id] += similarity * rating
                    item_weights[item_id] += similarity
        
        # Calcular scores finales
        recommendations = []
        for item_id in item_scores:
            if item_weights[item_id] > 0:
                score = item_scores[item_id] / item_weights[item_id]
                recommendations.append({
                    'item_id': item_id,
                    'score': score,
                    'similarity_sum': item_weights[item_id]
                })
        
        # Si no hay suficientes recomendaciones, agregar items populares
        if len(recommendations) < top_n:
            popular_items = self._get_popular_items_fallback(
                top_n - len(recommendations), 
                item_col, 
                exclude_items=user_items | {r['item_id'] for r in recommendations}
            )
            recommendations.extend(popular_items)
        
        # Ordenar por score
        recommendations.sort(key=lambda x: x['score'], reverse=True)
        
        return recommendations[:top_n]
    
    def _get_popular_items_fallback(self, top_n: int, item_col: str = "item_id", 
                                    exclude_items: set = None) -> List[Dict[str, Any]]:
        """
        Obtiene items populares como fallback cuando no hay suficientes similitudes.
        
        Args:
            top_n: Número de items a retornar
            item_col: Nombre de la columna de item
            exclude_items: Items a excluir
        
        Returns:
            Lista de items populares
        """
        if exclude_items is None:
            exclude_items = set()
        
        # Contar interacciones por item
        if len(self.matrix_df) > 0:
            item_counts = self.matrix_df.groupby(item_col).agg({
                'rating': 'mean',
                'interaction_count': 'sum'
            }).reset_index()
            
            # Filtrar items excluidos
            item_counts = item_counts[~item_counts[item_col].isin(exclude_items)]
            
            # Ordenar por número de interacciones y rating promedio
            item_counts['popularity_score'] = (
                item_counts['interaction_count'] * 0.7 + 
                item_counts['rating'] * 0.3
            )
            item_counts = item_counts.sort_values('popularity_score', ascending=False)
        else:
            item_counts = pd.DataFrame(columns=[item_col, 'rating', 'interaction_count', 'popularity_score'])
        
        # Si no hay suficientes, usar todos los items disponibles
        all_items = set(self.item_ids) - exclude_items
        if len(item_counts) < top_n:
            for item_id in all_items:
                if item_id not in item_counts[item_col].values:
                    new_row = pd.DataFrame([{
                        item_col: item_id,
                        'rating': 3.5,  # Rating ligeramente positivo para items nuevos
                        'interaction_count': 1,
                        'popularity_score': 1.0
                    }])
                    item_counts = pd.concat([item_counts, new_row], ignore_index=True)
        
        # Si aún no hay suficientes, crear items genéricos
        if len(item_counts) < top_n:
            for i in range(top_n - len(item_counts)):
                item_counts = pd.concat([
                    item_counts,
                    pd.DataFrame([{
                        item_col: f'item_recommend_{i+1}',
                        'rating': 3.5,
                        'interaction_count': 1,
                        'popularity_score': 0.5
                    }])
                ], ignore_index=True)
        
        recommendations = []
        for _, row in item_counts.head(top_n).iterrows():
            recommendations.append({
                'item_id': row[item_col],
                'score': float(row['rating']) if pd.notna(row['rating']) else 3.5,
                'similarity_sum': float(row['interaction_count']) if pd.notna(row['interaction_count']) else 1.0,
                'method': 'popular'
            })
        
        return recommendations


def load_datasets_pandas() -> Tuple[Optional[pd.DataFrame], Optional[pd.DataFrame]]:
    """
    Carga los datasets necesarios desde archivos CSV.
    
    Returns:
        Tupla (context_df, users_events_df)
    """
    print("=" * 80)
    print("CARGANDO DATASETS (PANDAS)")
    print("=" * 80)
    
    # Cargar dataset de usuarios/eventos (principal)
    users_events_path = "data/processed/pandas_users_events.csv"
    users_events_df = None
    
    if os.path.exists(users_events_path):
        print(f"\n[1/2] Cargando dataset de usuarios/eventos desde {users_events_path}...")
        try:
            users_events_df = pd.read_csv(users_events_path, encoding='utf-8')
            print(f"  ✓ {len(users_events_df)} registros cargados")
            print(f"  ✓ Columnas: {', '.join(users_events_df.columns[:5])}...")
        except Exception as e:
            print(f"  ✗ Error cargando: {e}")
    else:
        print(f"\n[1/2] Dataset no encontrado en {users_events_path}")
        print("  Ejecutar primero: python pandas_users_events_pipeline.py")
    
    # También cargar eventos directamente para tener más items recomendables
    events_path = "data/processed/pandas_events.csv"
    events_df = None
    
    if os.path.exists(events_path):
        print(f"\n[2/2] Cargando eventos adicionales desde {events_path}...")
        try:
            events_df = pd.read_csv(events_path, encoding='utf-8')
            print(f"  ✓ {len(events_df)} eventos cargados")
            
            # Agregar eventos como items recomendables (sin interacciones de usuario)
            if users_events_df is not None:
                # Crear registros para eventos que no tienen interacciones
                if 'event_id' in events_df.columns and 'name' in events_df.columns:
                    event_items = set(events_df['event_id'].unique())
                    existing_items = set(users_events_df['item_id'].dropna().unique())
                    new_items = event_items - existing_items
                    
                    if len(new_items) > 0:
                        print(f"  ✓ Agregando {len(new_items)} eventos como items recomendables")
                        # Crear registros dummy para estos eventos (rating neutral)
                        new_rows = []
                        for event_id in new_items:
                            event_row = events_df[events_df['event_id'] == event_id].iloc[0]
                            new_rows.append({
                                'user_id': None,  # Sin usuario específico
                                'item_id': event_id,
                                'rating': 3.0,  # Rating neutral
                                'source': event_row.get('source', 'event'),
                                'type': 'event',
                                'event_name': event_row.get('name', ''),
                                'venue_name': event_row.get('venue_name', ''),
                                'venue_city': event_row.get('venue_city', '')
                            })
                        
                        new_df = pd.DataFrame(new_rows)
                        users_events_df = pd.concat([users_events_df, new_df], ignore_index=True)
                        print(f"  ✓ Total registros después de agregar eventos: {len(users_events_df)}")
        except Exception as e:
            print(f"  ⚠ Error cargando eventos adicionales: {e}")
    
    return None, users_events_df  # context_df no necesario para versión básica


def prepare_recommendation_data_pandas(df: pd.DataFrame) -> pd.DataFrame:
    """
    Prepara datos para el motor de recomendación.
    
    Args:
        df: DataFrame con datos de usuarios y eventos
    
    Returns:
        DataFrame preparado con ratings
    """
    print("\nPreparando datos para recomendación...")
    
    # Crear rating compuesto
    df_prepared = df.copy()
    
    # Determinar columnas de usuario e item
    if 'user_id' in df.columns:
        user_col = 'user_id'
    elif 'username' in df.columns:
        user_col = 'username'
    else:
        user_col = df.columns[0]  # Primera columna como fallback
    
    if 'item_id' in df.columns:
        item_col = 'item_id'
    elif 'id' in df.columns:
        item_col = 'id'
    else:
        item_col = df.columns[1] if len(df.columns) > 1 else df.columns[0]
    
    # Filtrar NaN en user_id e item_id
    df_prepared = df_prepared.dropna(subset=[user_col, item_col])
    
    # Crear rating si no existe o está vacío
    if 'rating' not in df_prepared.columns or df_prepared['rating'].isna().all():
        print("  Creando ratings desde score/sentiment...")
        if 'score' in df_prepared.columns and df_prepared['score'].notna().any():
            max_score = df_prepared['score'].max()
            if max_score > 0:
                df_prepared['rating'] = (df_prepared['score'] / max_score) * 5.0
            else:
                df_prepared['rating'] = 3.0
        elif 'sentiment_score' in df_prepared.columns and df_prepared['sentiment_score'].notna().any():
            df_prepared['rating'] = ((df_prepared['sentiment_score'] + 1) / 2) * 5.0
        else:
            # Asignar ratings basados en tipo y fuente
            print("  Asignando ratings por defecto basados en tipo...")
            df_prepared['rating'] = df_prepared.apply(
                lambda row: 4.5 if row.get('type') == 'comment' and row.get('sentiment') == 'positive' 
                else 4.0 if row.get('type') == 'event'
                else 3.5 if row.get('type') == 'comment'
                else 3.0, axis=1
            )
    
    # Rellenar NaN en rating con valor por defecto
    df_prepared['rating'] = df_prepared['rating'].fillna(3.0)
    
    # Asegurar que rating esté en rango 0-5
    df_prepared['rating'] = df_prepared['rating'].clip(0, 5)
    
    # Agregar por usuario-item (promedio de ratings)
    df_prepared = df_prepared.groupby([user_col, item_col]).agg({
        'rating': ['mean', 'count']
    }).reset_index()
    
    df_prepared.columns = [user_col, item_col, 'rating', 'interaction_count']
    
    print(f"  ✓ {len(df_prepared)} interacciones usuario-item preparadas")
    print(f"  ✓ Ratings en rango: {df_prepared['rating'].min():.2f} - {df_prepared['rating'].max():.2f}")
    
    return df_prepared


def generate_recommendations_pandas(
    cf_engine: CollaborativeFilteringPandas,
    user_id: str,
    method: str = "pearson",
    top_n: int = 10
) -> List[Dict[str, Any]]:
    """
    Genera recomendaciones para un usuario.
    
    Args:
        cf_engine: Motor de Collaborative Filtering
        user_id: ID del usuario
        method: Método de similitud
        top_n: Número de recomendaciones
    
    Returns:
        Lista de recomendaciones
    """
    print(f"\nGenerando recomendaciones para usuario: {user_id}")
    print(f"  Método: {method}")
    print(f"  Top N: {top_n}")
    
    recommendations = cf_engine.recommend(
        user_id, method=method, top_n=top_n
    )
    
    print(f"  ✓ {len(recommendations)} recomendaciones generadas")
    
    return recommendations


def save_recommendations_to_csv(
    recommendations: List[Dict[str, Any]],
    user_id: str,
    method: str,
    output_path: str = "data/final/pandas_recommendation_output.csv"
) -> None:
    """
    Guarda recomendaciones en archivo CSV.
    
    Args:
        recommendations: Lista de recomendaciones
        user_id: ID del usuario
        method: Método usado
        output_path: Ruta del archivo de salida
    """
    if not recommendations:
        print("  ⚠ No hay recomendaciones para guardar")
        return
    
    # Preparar datos para CSV
    output_data = []
    for i, rec in enumerate(recommendations, 1):
        output_data.append({
            'user_id': user_id,
            'method': method,
            'rank': i,
            'item_id': rec.get('item_id', ''),
            'score': rec.get('score', 0.0),
            'similarity_sum': rec.get('similarity_sum', 0.0)
        })
    
    df_output = pd.DataFrame(output_data)
    
    # Crear directorio si no existe
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Guardar (append si el archivo existe)
    if os.path.exists(output_path):
        df_existing = pd.read_csv(output_path, encoding='utf-8')
        df_output = pd.concat([df_existing, df_output], ignore_index=True)
    
    df_output.to_csv(output_path, index=False, encoding='utf-8')
    print(f"  ✓ Recomendaciones guardadas en: {output_path}")


def compare_methods_pandas(
    cf_engine: CollaborativeFilteringPandas,
    user_id: str,
    methods: List[str] = ["manhattan", "euclidean", "pearson", "cosine"],
    top_n: int = 5
) -> Dict[str, List[Dict[str, Any]]]:
    """
    Compara diferentes métodos de similitud.
    
    Args:
        cf_engine: Motor de Collaborative Filtering
        user_id: ID del usuario
        methods: Lista de métodos a comparar
        top_n: Número de recomendaciones por método
    
    Returns:
        Diccionario con recomendaciones por método
    """
    print("\n" + "=" * 80)
    print("COMPARANDO MÉTODOS DE SIMILITUD")
    print("=" * 80)
    
    results = {}
    
    for method in methods:
        print(f"\n[{method.upper()}]")
        recommendations = generate_recommendations_pandas(
            cf_engine, user_id, method=method, top_n=top_n
        )
        results[method] = recommendations
        
        # Guardar recomendaciones
        save_recommendations_to_csv(
            recommendations, user_id, method,
            output_path="data/final/pandas_recommendation_output.csv"
        )
    
    return results


def main():
    """Función principal."""
    print("=" * 80)
    print("MOTOR DE RECOMENDACIÓN TURÍSTICA")
    print("Collaborative Filtering con PANDAS")
    print("=" * 80)
    
    try:
        # 1. Cargar datasets
        context_df, users_events_df = load_datasets_pandas()
        
        if users_events_df is None or len(users_events_df) == 0:
            print("\n" + "=" * 80)
            print("ERROR: DATASET REQUERIDO NO ENCONTRADO")
            print("=" * 80)
            print("\nPara solucionarlo:")
            print("  1. Ejecutar: python pandas_users_events_pipeline.py")
            print("  2. Verificar que existe: data/processed/pandas_users_events.csv")
            return 1
        
        # 2. Preparar datos
        df_prepared = prepare_recommendation_data_pandas(users_events_df)
        
        if len(df_prepared) == 0:
            print("\n⚠ No hay datos suficientes para generar recomendaciones")
            return 1
        
        # 2.5. Agregar eventos como items recomendables (sin interacciones de usuario)
        print("\nAgregando eventos como items recomendables...")
        events_df = None
        events_path = "data/processed/pandas_events.csv"
        
        if os.path.exists(events_path):
            try:
                events_df = pd.read_csv(events_path, encoding='utf-8')
                print(f"  ✓ {len(events_df)} eventos cargados")
                
                # Obtener items existentes
                user_col = 'user_id' if 'user_id' in df_prepared.columns else 'username'
                item_col = 'item_id' if 'item_id' in df_prepared.columns else 'id'
                existing_items = set(df_prepared[item_col].dropna().unique())
                
                # Agregar eventos que no están en las interacciones
                if 'event_id' in events_df.columns:
                    event_items = set(events_df['event_id'].dropna().unique())
                    new_items = event_items - existing_items
                    
                    if len(new_items) > 0:
                        print(f"  ✓ Agregando {len(new_items)} eventos como items recomendables")
                        new_rows = []
                        for event_id in new_items:
                            event_row = events_df[events_df['event_id'] == event_id]
                            if len(event_row) > 0:
                                event_row = event_row.iloc[0]
                                new_rows.append({
                                    user_col: None,  # Sin usuario (item disponible para recomendar)
                                    item_col: event_id,
                                    'rating': 3.5,  # Rating neutral para items nuevos
                                    'interaction_count': 1
                                })
                        
                        if new_rows:
                            new_df = pd.DataFrame(new_rows)
                            df_prepared = pd.concat([df_prepared, new_df], ignore_index=True)
                            print(f"  ✓ Total items después de agregar eventos: {df_prepared[item_col].nunique()}")
            except Exception as e:
                print(f"  ⚠ Error agregando eventos: {e}")
        
        # 3. Construir matriz usuario-item
        print("\n" + "=" * 80)
        print("CONSTRUYENDO MATRIZ USUARIO-ITEM")
        print("=" * 80)
        
        cf_engine = CollaborativeFilteringPandas()
        
        # Determinar columnas
        user_col = 'user_id' if 'user_id' in df_prepared.columns else 'username'
        item_col = 'item_id' if 'item_id' in df_prepared.columns else 'id'
        
        # Filtrar filas con user_id None para la matriz (pero mantener items disponibles)
        df_for_matrix = df_prepared[df_prepared[user_col].notna()].copy()
        
        if len(df_for_matrix) > 0:
            cf_engine.build_matrix(df_for_matrix, user_col=user_col, item_col=item_col, rating_col='rating')
            
            # Agregar items que no están en la matriz pero están disponibles
            all_items_in_data = set(df_prepared[item_col].dropna().unique())
            items_in_matrix = set(cf_engine.item_ids)
            new_items_for_recommendation = all_items_in_data - items_in_matrix
            
            if len(new_items_for_recommendation) > 0:
                print(f"  ✓ Agregando {len(new_items_for_recommendation)} items adicionales para recomendación")
                cf_engine.item_ids.extend(list(new_items_for_recommendation))
        else:
            print("  ⚠ No hay interacciones usuario-item, usando solo items disponibles")
            # Si no hay interacciones, crear matriz mínima
            all_items = df_prepared[item_col].dropna().unique().tolist()
            cf_engine.item_ids = all_items
            cf_engine.user_ids = []
            cf_engine.matrix_df = pd.DataFrame()
        
        # 4. Generar recomendaciones para usuarios de ejemplo
        print("\n" + "=" * 80)
        print("GENERANDO RECOMENDACIONES")
        print("=" * 80)
        
        # Obtener algunos usuarios para probar (filtrar NaN)
        valid_users = [u for u in cf_engine.user_ids if pd.notna(u) and str(u).strip()]
        sample_users = valid_users[:min(5, len(valid_users))]
        
        if len(sample_users) == 0:
            print("⚠ No hay usuarios válidos para generar recomendaciones")
            return 1
        
        print(f"\nGenerando recomendaciones para {len(sample_users)} usuarios...")
        
        all_recommendations = []
        
        for user_id in sample_users:
            print(f"\n{'='*80}")
            print(f"Usuario: {user_id}")
            print(f"{'='*80}")
            
            # Comparar métodos
            results = compare_methods_pandas(
                cf_engine, user_id, 
                methods=["manhattan", "euclidean", "pearson", "cosine"],
                top_n=5
            )
            
            # Agregar a lista general
            for method, recs in results.items():
                for rec in recs:
                    rec['user_id'] = user_id
                    rec['method'] = method
                    all_recommendations.append(rec)
        
        # 5. Guardar todas las recomendaciones
        if all_recommendations:
            df_all = pd.DataFrame(all_recommendations)
            final_path = "data/final/pandas_recommendation_output.csv"
            os.makedirs(os.path.dirname(final_path), exist_ok=True)
            df_all.to_csv(final_path, index=False, encoding='utf-8')
            print(f"\n✓ Todas las recomendaciones guardadas en: {final_path}")
        
        print("\n" + "=" * 80)
        print("PIPELINE COMPLETADO EXITOSAMENTE")
        print("=" * 80)
        print(f"\nResumen:")
        print(f"  - Usuarios procesados: {len(sample_users)}")
        print(f"  - Total recomendaciones: {len(all_recommendations)}")
        print(f"  - Archivo final: data/final/pandas_recommendation_output.csv")
        
        return 0
        
    except Exception as e:
        print(f"\n[ERROR] Error en el pipeline: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

