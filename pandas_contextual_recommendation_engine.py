"""
Motor de Recomendación Contextual con Emociones y Contexto (PANDAS)
====================================================================
Versión mejorada que integra:
- Análisis de emociones del usuario
- Contexto meteorológico y de accesibilidad
- Reglas inteligentes de recomendación
"""

import os
import sys
import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime

# Configurar encoding UTF-8 para Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except:
        pass

# Importar módulos de emociones y contexto
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from modules.emotions.emotion_analyzer import (
    analyze_emotions,
    get_user_emotional_state,
    get_emotion_recommendation_rules
)
from modules.context.context_analyzer import (
    get_weather_context,
    get_contextual_recommendations
)
from pandas_recommendation_engine import CollaborativeFilteringPandas
from modules.places.place_catalog import interactions_from_comments, place_metadata


class ContextualRecommendationEngine:
    """
    Motor de recomendación que integra Collaborative Filtering con análisis de emociones y contexto.
    """
    
    def __init__(self):
        """Inicializa el motor contextual."""
        self.cf_engine = CollaborativeFilteringPandas()
        self.user_emotions = {}
        self.user_texts = {}
        self.context_cache = {}
    
    def analyze_user_emotions(self, user_id: str, user_texts: List[str]) -> Dict[str, Any]:
        """
        Analiza emociones de un usuario basándose en sus textos.
        
        Args:
            user_id: ID del usuario
            user_texts: Lista de textos del usuario (comentarios, posts, etc.)
        
        Returns:
            Diccionario con estado emocional del usuario
        """
        if not user_texts:
            return {
                'dominant_emotion': None,
                'emotion_distribution': {},
                'confidence': 0.0,
                'recommendation_rules': {}
            }
        
        emotional_state = get_user_emotional_state(user_texts)
        self.user_emotions[user_id] = emotional_state
        self.user_texts[user_id] = user_texts
        
        return emotional_state
    
    def get_contextual_recommendations(
        self,
        user_id: str,
        base_recommendations: List[Dict[str, Any]],
        user_location: Optional[Dict[str, float]] = None,
        items_info: Optional[pd.DataFrame] = None,
        method: str = "pearson",
        top_n: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Aplica contexto y emociones a recomendaciones base.
        
        Args:
            user_id: ID del usuario
            base_recommendations: Recomendaciones base del Collaborative Filtering
            user_location: Ubicación del usuario {'lat': float, 'lon': float}
            items_info: DataFrame con información detallada de items
            method: Método de similitud usado
            top_n: Número de recomendaciones finales
        
        Returns:
            Lista de recomendaciones contextualizadas
        """
        # Obtener emoción del usuario
        user_emotion = None
        emotion_rules = {}
        
        if user_id in self.user_emotions:
            emotional_state = self.user_emotions[user_id]
            user_emotion = emotional_state.get('dominant_emotion')
            emotion_rules = emotional_state.get('recommendation_rules', {})
        
        # Convertir recomendaciones base a formato para análisis de contexto
        items_for_context = []
        
        for rec in base_recommendations:
            item_id = rec.get('item_id')
            
            # Obtener información del item si está disponible
            item_info = {'id': item_id, 'name': str(item_id), 'type': 'unknown'}
            
            if items_info is not None and not items_info.empty:
                item_row = items_info[items_info.get('event_id', items_info.columns[0]) == item_id]
                if not item_row.empty:
                    item_info = item_row.iloc[0].to_dict()
                    tags = item_info.get('tags')
                    if isinstance(tags, str):
                        item_info['tags'] = [tag.strip() for tag in tags.split(',') if tag.strip()]
            
            item_info['id'] = item_id
            if not isinstance(item_info.get('name'), str) or not item_info.get('name'):
                item_info['name'] = str(item_id)
            
            item_info['score'] = rec.get('score', 0.0)
            item_info['similarity_sum'] = rec.get('similarity_sum', 0.0)
            item_info['method'] = rec.get('method', method)
            
            items_for_context.append(item_info)
        
        # Aplicar análisis de contexto
        contextualized = get_contextual_recommendations(
            items_for_context,
            user_emotion=user_emotion,
            user_location=user_location
        )
        
        # Convertir de vuelta al formato de recomendaciones
        final_recommendations = []
        for item in contextualized:
            if item.get('suitable', True):  # Solo incluir items adecuados
                final_recommendations.append({
                    'item_id': item.get('id'),
                    'item_name': item.get('name', str(item.get('id'))),
                    'base_score': item.get('score', 0.0),
                    'contextual_score': item.get('contextual_score', 0.0),
                    'context_adjustment': item.get('context_analysis', {}).get('score_adjustment', 0.0),
                    'context_reasons': item.get('context_analysis', {}).get('reasons', []),
                    'context_warnings': item.get('context_analysis', {}).get('warnings', []),
                    'user_emotion': user_emotion,
                    'method': item.get('method', method),
                    'similarity_sum': item.get('similarity_sum', 0.0)
                })
        
        # Ordenar por score contextualizado
        final_recommendations.sort(key=lambda x: x['contextual_score'], reverse=True)
        
        return final_recommendations[:top_n]
    
    def recommend_with_context(
        self,
        user_id: str,
        user_texts: Optional[List[str]] = None,
        user_location: Optional[Dict[str, float]] = None,
        items_info: Optional[pd.DataFrame] = None,
        method: str = "pearson",
        top_n: int = 10,
        min_similarity: float = 0.0
    ) -> List[Dict[str, Any]]:
        """
        Genera recomendaciones completas con contexto y emociones.
        
        Args:
            user_id: ID del usuario
            user_texts: Textos del usuario para análisis emocional (opcional)
            user_location: Ubicación del usuario (opcional)
            items_info: DataFrame con información de items (opcional)
            method: Método de similitud
            top_n: Número de recomendaciones
            min_similarity: Similitud mínima
        
        Returns:
            Lista de recomendaciones contextualizadas
        """
        # Analizar emociones si se proporcionan textos
        if user_texts:
            self.analyze_user_emotions(user_id, user_texts)
        
        # Obtener recomendaciones base del Collaborative Filtering
        base_recommendations = self.cf_engine.recommend(
            user_id=user_id,
            method=method,
            top_n=top_n * 2,  # Obtener más para filtrar después
            min_similarity=min_similarity
        )
        
        # Aplicar contexto
        contextual_recommendations = self.get_contextual_recommendations(
            user_id=user_id,
            base_recommendations=base_recommendations,
            user_location=user_location,
            items_info=items_info,
            method=method,
            top_n=top_n
        )
        
        return contextual_recommendations


def load_user_texts_for_emotion_analysis(df_users_events: pd.DataFrame, user_id: str) -> List[str]:
    """
    Carga textos de un usuario desde el dataset para análisis emocional.
    
    Args:
        df_users_events: DataFrame con datos de usuarios y eventos
        user_id: ID del usuario
    
    Returns:
        Lista de textos del usuario
    """
    user_data = df_users_events[df_users_events.get('user_id') == user_id]
    
    texts = []
    for col in ['text', 'comment', 'review', 'content', 'body']:
        if col in user_data.columns:
            texts.extend(user_data[col].dropna().astype(str).tolist())
    
    return texts


def main():
    """Función principal para generar recomendaciones contextuales."""
    print("=" * 80)
    print("MOTOR DE RECOMENDACIÓN CONTEXTUAL")
    print("Con Análisis de Emociones y Contexto")
    print("=" * 80)
    
    # Cargar datasets
    print("\n" + "=" * 80)
    print("CARGANDO DATASETS")
    print("=" * 80)
    
    users_events_path = "data/processed/pandas_users_events.csv"
    comments_path = "data/processed/pandas_comments.csv"
    
    if not os.path.exists(comments_path) and not os.path.exists(users_events_path):
        print(f"[ERROR] No se encontró {comments_path}")
        print("Ejecutar primero: python pandas_users_events_pipeline.py")
        return
    
    source_path = comments_path if os.path.exists(comments_path) else users_events_path
    print(f"\n[1/2] Cargando comentarios reales desde {source_path}...")
    df_source = pd.read_csv(source_path)
    print(f"  ✓ {len(df_source)} registros cargados")
    
    print("\n[2/2] Resolviendo lugares mencionados en el texto...")
    df_interactions = interactions_from_comments(df_source)
    if df_interactions.empty:
        print("[ERROR] Ningún comentario real menciona un lugar del catálogo de Cusco")
        return
    
    interactions_path = "data/processed/pandas_real_place_interactions.csv"
    os.makedirs(os.path.dirname(interactions_path), exist_ok=True)
    df_interactions.to_csv(interactions_path, index=False, encoding="utf-8")
    print(f"  ✓ {len(df_interactions)} interacciones usuario-lugar")
    print(f"  ✓ {df_interactions['user_id'].nunique()} usuarios, {df_interactions['item_id'].nunique()} lugares")
    print(f"  ✓ Guardado en {interactions_path}")
    
    metadata = place_metadata()
    items_info = pd.DataFrame([
        {
            "event_id": name,
            "name": name,
            "tags": metadata[name]["tags"],
            "type": metadata[name]["type"],
        }
        for name in sorted(df_interactions["item_id"].unique())
        if name in metadata
    ])
    
    # Preparar datos
    print("\nPreparando datos para recomendación...")
    df_prepared = df_interactions.dropna(subset=["user_id", "item_id", "rating"]).copy()
    print(f"  ✓ {len(df_prepared)} interacciones preparadas")
    
    # Construir matriz
    print("\n" + "=" * 80)
    print("CONSTRUYENDO MATRIZ USUARIO-ITEM")
    print("=" * 80)
    
    engine = ContextualRecommendationEngine()
    engine.cf_engine.build_matrix(df_prepared, user_col="user_id", item_col="item_id", rating_col="rating")
    
    n_places = df_prepared["item_id"].nunique()
    places_per_user = df_prepared.groupby("user_id")["item_id"].nunique().sort_values(ascending=False)
    # Con historial, pero con algún lugar todavía sin mencionar.
    eligible = places_per_user[(places_per_user >= 2) & (places_per_user < n_places)]
    unique_users = eligible.head(12).index.tolist()
    
    print("\n" + "=" * 80)
    print("GENERANDO RECOMENDACIONES CONTEXTUALES")
    print("=" * 80)
    print("  Método: cosine (basta un lugar en común; Pearson exigía dos)")
    
    all_recommendations = []
    
    for user_id in unique_users:
        print(f"\n{'=' * 80}")
        print(f"Usuario: {user_id}")
        print("=" * 80)
        
        # Cargar textos del usuario para análisis emocional
        user_texts = df_interactions.loc[
            df_interactions["user_id"] == user_id, "text"
        ].dropna().astype(str).drop_duplicates().tolist()
        
        if user_texts:
            print(f"\n[1/3] Analizando emociones del usuario ({len(user_texts)} textos)...")
            emotional_state = engine.analyze_user_emotions(user_id, user_texts)
            print(f"  ✓ Emoción dominante: {emotional_state.get('dominant_emotion', 'N/A')}")
            print(f"  ✓ Confianza: {emotional_state.get('confidence', 0.0):.2f}")
        else:
            print(f"\n[1/3] No se encontraron textos para análisis emocional")
        
        # Ubicación por defecto (Cusco)
        user_location = {'lat': -13.5319, 'lon': -71.9675}
        
        print(f"\n[2/3] Generando recomendaciones contextuales...")
        recommendations = engine.recommend_with_context(
            user_id=user_id,
            user_texts=user_texts if user_texts else None,
            user_location=user_location,
            items_info=items_info,
            method="cosine",
            top_n=5
        )
        
        print(f"  ✓ {len(recommendations)} recomendaciones generadas")
        
        # Mostrar recomendaciones
        print(f"\n[3/3] Recomendaciones para {user_id}:")
        for i, rec in enumerate(recommendations, 1):
            print(f"\n  {i}. {rec.get('item_name', rec.get('item_id'))}")
            print(f"     Score base: {rec.get('base_score', 0.0):.2f}")
            print(f"     Score contextual: {rec.get('contextual_score', 0.0):.2f}")
            if rec.get('user_emotion'):
                print(f"     Emoción considerada: {rec['user_emotion']}")
            if rec.get('context_reasons'):
                print(f"     Razones: {', '.join(rec['context_reasons'])}")
            if rec.get('context_warnings'):
                print(f"     ⚠ Advertencias: {', '.join(rec['context_warnings'])}")
        
        # Guardar recomendaciones
        for rec in recommendations:
            rec['user_id'] = user_id
            rec['timestamp'] = datetime.now().isoformat()
            reasons = rec.get('context_reasons') or []
            warnings = rec.get('context_warnings') or []
            rec['context_reasons'] = '; '.join(reasons) if isinstance(reasons, list) else reasons
            rec['context_warnings'] = '; '.join(warnings) if isinstance(warnings, list) else warnings
            all_recommendations.append(rec)
    
    # Guardar todas las recomendaciones
    output_path = "data/final/pandas_contextual_recommendations.csv"
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    if all_recommendations:
        df_recommendations = pd.DataFrame(all_recommendations)
        df_recommendations.to_csv(output_path, index=False, encoding='utf-8')
        print(f"\n{'=' * 80}")
        print("PIPELINE COMPLETADO EXITOSAMENTE")
        print("=" * 80)
        print(f"\nResumen:")
        print(f"  - Usuarios procesados: {len(unique_users)}")
        print(f"  - Total recomendaciones: {len(all_recommendations)}")
        print(f"  - Archivo final: {output_path}")
    else:
        print("\n[WARN] No se generaron recomendaciones")


if __name__ == "__main__":
    main()


