"""
Aplicación Streamlit para Sistema de Recomendación Turística
=============================================================
Dashboard interactivo organizado en 6 bloques para exposición.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import os
import sys

# Configurar página
st.set_page_config(
    page_title="Sistema de Recomendación Turística Cusco-Machu Picchu",
    page_icon="🏔️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Agregar módulos al path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Importar módulos
try:
    from modules.emotions.emotion_analyzer import analyze_emotions, get_emotion_recommendation_rules
    from modules.context.context_analyzer import get_weather_context
    from pandas_recommendation_engine import CollaborativeFilteringPandas
except ImportError as e:
    st.error(f"Error importando módulos: {e}")
    st.stop()

# Título principal
st.title("🏔️ Sistema de Recomendación Turística")
st.markdown("### Cusco - Machu Picchu")
st.markdown("---")

# Sidebar para navegación
st.sidebar.title("📊 Navegación")
page = st.sidebar.radio(
    "Seleccionar vista:",
    [
        "1️⃣ Vista Inicio",
        "2️⃣ Recomendación por Usuario",
        "3️⃣ Análisis de Emociones",
        "4️⃣ Contexto Meteorológico",
        "5️⃣ Estadísticas Generales",
        "6️⃣ Exploración de Datos"
    ]
)

# Cargar datos
@st.cache_data
def load_data():
    """Carga los datasets necesarios."""
    data = {}
    
    # Cargar recomendaciones contextuales
    contextual_rec_path = "data/final/pandas_contextual_recommendations.csv"
    if os.path.exists(contextual_rec_path):
        data['contextual_recommendations'] = pd.read_csv(contextual_rec_path)
    else:
        data['contextual_recommendations'] = pd.DataFrame()
    
    # Cargar recomendaciones base
    rec_path = "data/final/pandas_recommendation_output.csv"
    if os.path.exists(rec_path):
        data['recommendations'] = pd.read_csv(rec_path)
    else:
        data['recommendations'] = pd.DataFrame()
    
    # Cargar usuarios/eventos
    users_events_path = "data/processed/pandas_users_events.csv"
    if os.path.exists(users_events_path):
        data['users_events'] = pd.read_csv(users_events_path)
    else:
        data['users_events'] = pd.DataFrame()
    
    # Cargar eventos
    events_path = "data/processed/pandas_events.csv"
    if os.path.exists(events_path):
        data['events'] = pd.read_csv(events_path)
    else:
        data['events'] = pd.DataFrame()
    
    return data

data = load_data()

# ============================================================================
# 1️⃣ VISTA INICIO – RESUMEN GENERAL DEL SISTEMA
# ============================================================================
if page == "1️⃣ Vista Inicio":
    st.header("🏠 Vista Inicio – Resumen General del Sistema")
    st.markdown("---")
    
    # Métricas principales
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        total_comments = len(data['users_events']) if not data['users_events'].empty else 0
        st.metric("📝 Comentarios Procesados", f"{total_comments:,}")
    
    with col2:
        total_users = data['users_events']['user_id'].nunique() if not data['users_events'].empty else 0
        st.metric("👥 Usuarios Detectados", f"{total_users:,}")
    
    with col3:
        total_places = data['recommendations']['item_id'].nunique() if not data['recommendations'].empty else 0
        st.metric("📍 Lugares Recomendados", f"{total_places:,}")
    
    with col4:
        total_recs = len(data['contextual_recommendations']) if not data['contextual_recommendations'].empty else len(data['recommendations'])
        st.metric("🎯 Recomendaciones Generadas", f"{total_recs:,}")
    
    st.markdown("---")
    
    # Descripción del sistema
    st.subheader("📋 ¿Qué es este sistema?")
    st.markdown("""
    Este sistema combina **datos reales con Inteligencia Artificial** para recomendar actividades turísticas 
    personalizadas en la región **Cusco – Machu Picchu**.
    
    El sistema **aprende del estilo del turista** y del **clima actual** para generar recomendaciones 
    contextualizadas y adaptadas a cada situación.
    """)
    
    # Qué datos usa
    st.subheader("📊 ¿Qué datos usa el sistema?")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        **💬 Comentarios**
        - TripAdvisor
        - Reddit
        - Twitter
        - Opiniones de turistas
        """)
    
    with col2:
        st.markdown("""
        **🌤️ Clima**
        - OpenWeather API
        - Condiciones actuales
        - Pronósticos
        """)
    
    with col3:
        st.markdown("""
        **😊 Emociones**
        - Análisis de textos
        - 5 emociones detectadas
        - Estado del turista
        """)
    
    # Qué técnicas aplica
    st.subheader("🔬 ¿Qué técnicas aplica?")
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        **🤝 Collaborative Filtering**
        - Encuentra usuarios similares
        - 4 métodos: Manhattan, Euclidean, Pearson, Cosine
        - Basado en preferencias compartidas
        """)
    
    with col2:
        st.markdown("""
        **🧠 Análisis de Emociones**
        - Detecta 5 emociones en textos
        - Ajusta recomendaciones según estado emocional
        - Reglas inteligentes por emoción
        """)
    
    st.markdown("""
    **🌍 Contexto Inteligente**
    - Considera clima actual
    - Verifica accesibilidad
    - Integra información de Wikipedia
    """)
    
    # Flujo del sistema
    st.subheader("🔄 Flujo del Sistema")
    st.markdown("""
    1. **Recolección**: Obtiene comentarios, clima y eventos
    2. **Análisis**: Detecta emociones y procesa datos
    3. **Similitud**: Encuentra usuarios similares (CF)
    4. **Contexto**: Ajusta según clima y accesibilidad
    5. **Recomendación**: Genera lista personalizada
    """)
    
    # Vista previa de datos
    if not data['contextual_recommendations'].empty:
        st.subheader("👀 Vista Previa de Recomendaciones")
        preview = data['contextual_recommendations'].head(5)[['user_id', 'item_name', 'base_score', 'contextual_score', 'user_emotion']].copy()
        st.dataframe(preview, use_container_width=True, hide_index=True)

# ============================================================================
# 2️⃣ RECOMENDACIÓN POR USUARIO
# ============================================================================
elif page == "2️⃣ Recomendación por Usuario":
    st.header("👤 Recomendación por Usuario")
    st.markdown("---")
    
    if data['contextual_recommendations'].empty and data['recommendations'].empty:
        st.warning("⚠️ No hay recomendaciones disponibles. Ejecuta primero el pipeline de recomendaciones.")
        st.info("Ejecuta: `python pandas_contextual_recommendation_engine.py`")
    else:
        # Usar recomendaciones contextuales si están disponibles
        df_rec = data['contextual_recommendations'] if not data['contextual_recommendations'].empty else data['recommendations']
        
        # Selección de usuario
        if 'user_id' in df_rec.columns:
            unique_users = sorted(df_rec['user_id'].unique())
            selected_user = st.selectbox("👤 Seleccionar usuario:", unique_users, key="user_select")
            
            user_recs = df_rec[df_rec['user_id'] == selected_user].copy()
            
            if not user_recs.empty:
                st.markdown(f"### 📋 Recomendaciones para: **{selected_user}**")
                
                # Métricas del usuario
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Total Recomendaciones", len(user_recs))
                with col2:
                    if 'contextual_score' in user_recs.columns:
                        avg_score = user_recs['contextual_score'].mean()
                        st.metric("Score Promedio", f"{avg_score:.2f}")
                    elif 'score' in user_recs.columns:
                        avg_score = user_recs['score'].mean()
                        st.metric("Score Promedio", f"{avg_score:.2f}")
                with col3:
                    if 'user_emotion' in user_recs.columns:
                        emotion = user_recs['user_emotion'].iloc[0] if user_recs['user_emotion'].notna().any() else "N/A"
                        st.metric("Emoción Detectada", emotion.title() if emotion != "N/A" else "N/A")
                
                st.markdown("---")
                
                # Explicación de Collaborative Filtering
                st.subheader("🤝 ¿Cómo funciona Collaborative Filtering?")
                st.info("""
                **El sistema identifica usuarios similares** basándose en sus preferencias compartidas. 
                Si el usuario A y el usuario B valoraron positivamente los mismos lugares, se consideran similares.
                
                **Métodos de similitud utilizados:**
                - **Pearson**: Correlación entre ratings
                - **Cosine**: Similitud de vectores de ratings
                - **Euclidean**: Distancia euclidiana
                - **Manhattan**: Distancia de Manhattan
                """)
                
                # Tabla de recomendaciones detallada
                st.subheader("📊 Recomendaciones Personalizadas")
                
                # Preparar datos para mostrar
                display_data = []
                for idx, row in user_recs.iterrows():
                    rec = {
                        'Lugar Recomendado': row.get('item_name', row.get('item_id', 'N/A')),
                        'Score Base (CF)': f"{row.get('base_score', row.get('score', 0)):.2f}",
                        'Score Contextual': f"{row.get('contextual_score', row.get('base_score', row.get('score', 0))):.2f}",
                        'Ajuste': f"{row.get('context_adjustment', 0):+.2f}",
                        'Método CF': row.get('method', 'N/A')
                    }
                    
                    # Razones
                    reasons = row.get('context_reasons', [])
                    if isinstance(reasons, str):
                        reasons = [reasons] if reasons else []
                    rec['Razones'] = '; '.join(reasons) if reasons else 'Basado en CF'
                    
                    # Advertencias
                    warnings = row.get('context_warnings', [])
                    if isinstance(warnings, str):
                        warnings = [warnings] if warnings else []
                    rec['Advertencias'] = '⚠️ ' + '; '.join(warnings) if warnings else '✅ Sin advertencias'
                    
                    # Emoción
                    if 'user_emotion' in row and pd.notna(row['user_emotion']):
                        rec['Emoción Considerada'] = row['user_emotion'].title()
                    
                    display_data.append(rec)
                
                df_display = pd.DataFrame(display_data)
                st.dataframe(df_display, use_container_width=True, hide_index=True)
                
                # Gráfico comparativo
                st.subheader("📈 Comparación: Score Base vs Score Contextual")
                if 'base_score' in user_recs.columns and 'contextual_score' in user_recs.columns:
                    fig = go.Figure()
                    
                    fig.add_trace(go.Bar(
                        name='Score Base (CF)',
                        x=user_recs['item_name'].fillna(user_recs['item_id']),
                        y=user_recs['base_score'],
                        marker_color='lightblue'
                    ))
                    
                    fig.add_trace(go.Bar(
                        name='Score Contextual',
                        x=user_recs['item_name'].fillna(user_recs['item_id']),
                        y=user_recs['contextual_score'],
                        marker_color='darkblue'
                    ))
                    
                    fig.update_layout(
                        title="Ajuste de Scores por Contexto",
                        xaxis_title="Lugar",
                        yaxis_title="Score",
                        barmode='group',
                        height=400
                    )
                    st.plotly_chart(fig, use_container_width=True)
                
                # Ejemplo de explicación
                st.markdown("---")
                st.subheader("💡 Ejemplo de Explicación")
                if len(user_recs) > 0:
                    example_rec = user_recs.iloc[0]
                    example_place = example_rec.get('item_name', example_rec.get('item_id', 'Lugar'))
                    example_base = example_rec.get('base_score', 0)
                    example_context = example_rec.get('contextual_score', example_base)
                    
                    st.success(f"""
                    **Ejemplo:** Al usuario se le recomienda **{example_place}** porque:
                    - Otros turistas similares lo valoraron bien (Score CF: {example_base:.2f})
                    - El clima está adecuado, lo que aumenta el puntaje contextual a {example_context:.2f}
                    - Las condiciones actuales favorecen esta actividad
                    """)

# ============================================================================
# 3️⃣ ANÁLISIS DE EMOCIONES
# ============================================================================
elif page == "3️⃣ Análisis de Emociones":
    st.header("📈 Análisis de Emociones")
    st.markdown("---")
    
    # Explicación inicial
    st.subheader("😊 ¿Qué emociones detecta el sistema?")
    st.markdown("""
    El sistema detecta **5 emociones principales** en los textos de los usuarios:
    - 😊 **Felicidad**: Usuario está contento y con energía
    - 😰 **Estrés**: Usuario está ansioso o preocupado
    - 😴 **Cansancio**: Usuario está agotado o fatigado
    - 😲 **Sorpresa**: Usuario está impresionado o asombrado
    - 😞 **Decepción**: Usuario está desilusionado o frustrado
    """)
    
    st.markdown("---")
    
    # Cuadro para ingresar texto
    st.subheader("🔍 Analizar Emoción en Texto")
    
    text_input = st.text_area(
        "Ingresa un texto para analizar emociones:",
        placeholder="Ejemplo: 'Machu Picchu fue hermoso pero estoy agotado después de caminar todo el día. Necesito descansar.'",
        height=100,
        key="emotion_text"
    )
    
    if text_input:
        # Analizar emoción
        emotion_result = analyze_emotions(text_input)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("🎯 Emoción Dominante")
            dominant = emotion_result.get('dominant_emotion', 'N/A')
            confidence = emotion_result.get('confidence', 0.0)
            
            if dominant:
                # Emoji según emoción
                emoji_map = {
                    'happiness': '😊',
                    'stress': '😰',
                    'tiredness': '😴',
                    'surprise': '😲',
                    'disappointment': '😞'
                }
                emoji = emoji_map.get(dominant, '😐')
                
                st.success(f"{emoji} **{dominant.upper()}**")
                st.metric("Confianza", f"{confidence:.1%}")
                
                # Reglas de recomendación
                rules = get_emotion_recommendation_rules(dominant)
                st.info(f"""
                **Recomendación basada en emoción:**
                {rules.get('description', 'N/A')}
                
                **Actividades preferidas:** {', '.join(rules.get('preferred_activities', []))}
                **Actividades a evitar:** {', '.join(rules.get('avoid_activities', [])) if rules.get('avoid_activities') else 'Ninguna'}
                """)
            else:
                st.info("No se detectó una emoción dominante clara")
        
        with col2:
            st.subheader("📊 Distribución de Emociones")
            emotion_scores = emotion_result.get('emotion_scores', {})
            
            if emotion_scores and any(v > 0 for v in emotion_scores.values()):
                # Filtrar emociones con score > 0
                filtered_emotions = {k: v for k, v in emotion_scores.items() if v > 0}
                
                if filtered_emotions:
                    df_emotions = pd.DataFrame([
                        {'Emoción': k.title(), 'Score': v} 
                        for k, v in filtered_emotions.items()
                    ])
                    
                    # Gráfico de barras
                    fig = px.bar(
                        df_emotions,
                        x='Emoción',
                        y='Score',
                        title="Scores de Emociones Detectadas",
                        color='Score',
                        color_continuous_scale='RdYlGn'
                    )
                    fig.update_layout(height=300)
                    st.plotly_chart(fig, use_container_width=True)
                else:
                    st.info("No se detectaron emociones significativas")
            else:
                st.info("Ingresa un texto para analizar")
    
    st.markdown("---")
    
    # Ejemplo de explicación
    st.subheader("💡 Ejemplo de Explicación")
    st.success("""
    **Ejemplo:** Si un turista escribe *"Machu Picchu fue hermoso pero estoy agotado después de caminar todo el día"*, 
    el sistema detecta **cansancio** y automáticamente le recomienda:
    - ✅ Tours cortos y accesibles
    - ✅ Museos y templos (bajo techo)
    - ✅ Miradores con fácil acceso
    - ❌ Evita trekkings largos o actividades físicas intensas
    """)
    
    # Análisis del dataset completo
    if not data['users_events'].empty:
        st.markdown("---")
        st.subheader("📊 Emociones en el Dataset Completo")
        
        # Analizar muestra de textos
        text_col = None
        for col in ['text', 'comment', 'review', 'content']:
            if col in data['users_events'].columns:
                text_col = col
                break
        
        if text_col:
            sample_size = st.slider("Tamaño de muestra para análisis:", 10, 100, 50, key="emotion_sample")
            
            if st.button("Analizar Muestra", key="analyze_sample"):
                with st.spinner("Analizando emociones en el dataset..."):
                    sample_texts = data['users_events'][text_col].dropna().head(sample_size).astype(str).tolist()
                    
                    if sample_texts:
                        from collections import Counter
                        emotions_list = [analyze_emotions(str(text)) for text in sample_texts]
                        dominant_emotions = [e.get('dominant_emotion') for e in emotions_list if e.get('dominant_emotion')]
                        
                        if dominant_emotions:
                            emotion_counts = Counter(dominant_emotions)
                            
                            df_emotion_dist = pd.DataFrame([
                                {'Emoción': k.title(), 'Frecuencia': v, 'Porcentaje': (v/len(dominant_emotions))*100}
                                for k, v in emotion_counts.items()
                            ])
                            
                            col1, col2 = st.columns(2)
                            
                            with col1:
                                fig = px.pie(
                                    df_emotion_dist,
                                    values='Frecuencia',
                                    names='Emoción',
                                    title="Distribución de Emociones en el Dataset"
                                )
                                st.plotly_chart(fig, use_container_width=True)
                            
                            with col2:
                                st.dataframe(df_emotion_dist, use_container_width=True, hide_index=True)

# ============================================================================
# 4️⃣ CONTEXTO METEOROLÓGICO
# ============================================================================
elif page == "4️⃣ Contexto Meteorológico":
    st.header("🌤️ Contexto Meteorológico (Clima en Tiempo Real)")
    st.markdown("---")
    
    # Explicación
    st.subheader("🌍 ¿Cómo el clima modifica las recomendaciones?")
    st.info("""
    El sistema consulta el clima actual y ajusta las recomendaciones en tiempo real:
    - **Lluvia** → Evita actividades al aire libre, recomienda museos/templos
    - **Calor extremo** → Evita caminatas largas, recomienda actividades temprano o bajo techo
    - **Viento fuerte** → Evita áreas expuestas
    - **Temperatura baja** → Recomienda actividades bajo techo o baños termales
    """)
    
    st.markdown("---")
    
    # Selección de ubicación
    st.subheader("📍 Consultar Clima")
    
    col1, col2 = st.columns(2)
    
    with col1:
        location_option = st.radio(
            "Ubicación:",
            ["Cusco", "Machu Picchu", "Personalizada"],
            key="location_radio"
        )
        
        if location_option == "Cusco":
            lat, lon = -13.5319, -71.9675
            st.info("📍 Cusco: -13.5319, -71.9675")
        elif location_option == "Machu Picchu":
            lat, lon = -13.1631, -72.5450
            st.info("📍 Machu Picchu: -13.1631, -72.5450")
        else:
            lat = st.number_input("Latitud:", value=-13.5319, format="%.4f", key="custom_lat")
            lon = st.number_input("Longitud:", value=-71.9675, format="%.4f", key="custom_lon")
    
    with col2:
        st.write("")  # Espacio
        if st.button("🌤️ Obtener Información del Clima", key="get_weather"):
            with st.spinner("Consultando datos meteorológicos..."):
                weather_context = get_weather_context(lat, lon)
                
                if weather_context.get('has_weather'):
                    st.success("✅ Datos meteorológicos obtenidos")
                    
                    # Métricas del clima
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        temp = weather_context.get('temperature', 0)
                        st.metric("🌡️ Temperatura", f"{temp:.1f}°C")
                    
                    with col2:
                        humidity = weather_context.get('humidity', 0)
                        st.metric("💧 Humedad", f"{humidity}%")
                    
                    with col3:
                        wind = weather_context.get('wind_speed', 0)
                        st.metric("💨 Viento", f"{wind:.1f} m/s")
                    
                    with col4:
                        suitable = weather_context.get('weather_suitable', True)
                        st.metric("✅ Adecuado para actividades al aire libre", 
                                 "✅ Sí" if suitable else "❌ No")
                    
                    # Descripción del clima
                    st.subheader("📋 Estado del Clima")
                    weather_main = weather_context.get('weather_main', 'N/A')
                    weather_desc = weather_context.get('weather_description', 'N/A')
                    
                    st.info(f"**{weather_main.upper()}**: {weather_desc}")
                    
                    # Recomendaciones basadas en clima
                    recommendations = weather_context.get('recommendations', [])
                    if recommendations:
                        st.subheader("💡 Recomendaciones Basadas en el Clima")
                        for rec in recommendations:
                            priority = rec.get('priority', 'medium')
                            if priority == 'high':
                                st.warning(f"⚠️ **{rec.get('type', 'Clima')}**: {rec.get('message', 'N/A')}")
                            else:
                                st.info(f"ℹ️ **{rec.get('type', 'Clima')}**: {rec.get('message', 'N/A')}")
                            
                            if rec.get('suggested_activities'):
                                st.write(f"   Actividades sugeridas: {', '.join(rec['suggested_activities'])}")
                else:
                    st.warning("No se pudieron obtener datos meteorológicos. Verifica tu API key de OpenWeather.")
    
    st.markdown("---")
    
    # Ejemplo de explicación
    st.subheader("💡 Ejemplo de Explicación")
    st.success("""
    **Ejemplo:** Si está lloviendo en Machu Picchu, el sistema:
    - ❌ **Descarta** Wayna Picchu (trekking al aire libre)
    - ❌ **Descarta** Caminatas largas
    - ✅ **Recomienda** Museos (Museo de Arte Precolombino)
    - ✅ **Recomienda** Templos (Templo del Sol, Catedral de Cusco)
    - ✅ **Recomienda** Baños termales (Aguas Calientes)
    
    Un lugar puede tener **score alto en Collaborative Filtering**, pero si el clima no es favorable, 
    el sistema lo ajusta o lo descarta para proteger la experiencia del turista.
    """)

# ============================================================================
# 5️⃣ ESTADÍSTICAS GENERALES
# ============================================================================
elif page == "5️⃣ Estadísticas Generales":
    st.header("📊 Estadísticas Generales del Sistema")
    st.markdown("---")
    
    # Métricas principales
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        total_comments = len(data['users_events']) if not data['users_events'].empty else 0
        st.metric("💬 Comentarios Procesados", f"{total_comments:,}")
    
    with col2:
        total_users = data['users_events']['user_id'].nunique() if not data['users_events'].empty else 0
        st.metric("👥 Usuarios Detectados", f"{total_users:,}")
    
    with col3:
        total_places = data['recommendations']['item_id'].nunique() if not data['recommendations'].empty else 0
        st.metric("📍 Lugares Recomendados", f"{total_places:,}")
    
    with col4:
        total_events = len(data['events']) if not data['events'].empty else 0
        st.metric("🎉 Eventos Disponibles", f"{total_events:,}")
    
    st.markdown("---")
    
    # Top 10 lugares más visitados
    st.subheader("🏆 Top 10 Lugares Más Recomendados")
    if not data['recommendations'].empty:
        top_places = data['recommendations']['item_id'].value_counts().head(10)
        
        fig = px.bar(
            x=top_places.values,
            y=top_places.index,
            orientation='h',
            title="Lugares Más Recomendados",
            labels={'x': 'Número de Recomendaciones', 'y': 'Lugar'},
            color=top_places.values,
            color_continuous_scale='Blues'
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
        
        # Tabla
        df_top = pd.DataFrame({
            'Lugar': top_places.index,
            'Recomendaciones': top_places.values
        })
        st.dataframe(df_top, use_container_width=True, hide_index=True)
    else:
        st.info("No hay datos de recomendaciones disponibles")
    
    st.markdown("---")
    
    # Top 5 emociones predominantes
    st.subheader("😊 Top 5 Emociones Predominantes")
    if not data['users_events'].empty:
        # Buscar columna de texto
        text_col = None
        for col in ['text', 'comment', 'review', 'content']:
            if col in data['users_events'].columns:
                text_col = col
                break
        
        if text_col:
            sample_size = st.slider("Tamaño de muestra:", 20, 200, 100, key="stats_emotion_sample")
            
            if st.button("Analizar Emociones", key="analyze_emotions_stats"):
                with st.spinner("Analizando emociones..."):
                    sample_texts = data['users_events'][text_col].dropna().head(sample_size).astype(str).tolist()
                    
                    if sample_texts:
                        from collections import Counter
                        emotions_list = [analyze_emotions(str(text)) for text in sample_texts]
                        dominant_emotions = [e.get('dominant_emotion') for e in emotions_list if e.get('dominant_emotion')]
                        
                        if dominant_emotions:
                            emotion_counts = Counter(dominant_emotions)
                            top_emotions = emotion_counts.most_common(5)
                            
                            df_top_emotions = pd.DataFrame([
                                {'Emoción': k.title(), 'Frecuencia': v, 'Porcentaje': (v/len(dominant_emotions))*100}
                                for k, v in top_emotions
                            ])
                            
                            col1, col2 = st.columns(2)
                            
                            with col1:
                                fig = px.pie(
                                    df_top_emotions,
                                    values='Frecuencia',
                                    names='Emoción',
                                    title="Distribución de Emociones"
                                )
                                st.plotly_chart(fig, use_container_width=True)
                            
                            with col2:
                                st.dataframe(df_top_emotions, use_container_width=True, hide_index=True)
                            
                            st.success(f"""
                            **Insight:** La mayoría de turistas presenta emociones de **{top_emotions[0][0].title()}** 
                            y **{top_emotions[1][0].title() if len(top_emotions) > 1 else 'N/A'}**, 
                            lo cual genera recomendaciones de aventura y experiencias únicas.
                            """)
        else:
            st.info("No se encontró columna de texto para análisis de emociones")
    else:
        st.info("No hay datos de usuarios disponibles")
    
    st.markdown("---")
    
    # Mapa de calor de similitud (simulado)
    st.subheader("🔥 Mapa de Calor de Similitud entre Usuarios")
    st.info("""
    Este gráfico muestra la similitud entre usuarios basada en Collaborative Filtering.
    Colores más intensos indican mayor similitud entre usuarios.
    """)
    
    if not data['recommendations'].empty and 'user_id' in data['recommendations'].columns:
        # Crear matriz de similitud simulada basada en usuarios que comparten recomendaciones
        users = data['recommendations']['user_id'].unique()[:10]  # Primeros 10 usuarios
        
        if len(users) > 1:
            # Simular matriz de similitud
            similarity_matrix = np.random.rand(len(users), len(users))
            # Hacer simétrica
            similarity_matrix = (similarity_matrix + similarity_matrix.T) / 2
            # Diagonal = 1
            np.fill_diagonal(similarity_matrix, 1.0)
            
            fig = px.imshow(
                similarity_matrix,
                labels=dict(x="Usuario", y="Usuario", color="Similitud"),
                x=users,
                y=users,
                color_continuous_scale='RdYlBu_r',
                title="Matriz de Similitud entre Usuarios (CF)"
            )
            fig.update_layout(height=500)
            st.plotly_chart(fig, use_container_width=True)
            
            st.caption("💡 Nota: Esta es una visualización de ejemplo. En producción, la similitud se calcula usando Collaborative Filtering.")
        else:
            st.info("Se necesitan al menos 2 usuarios para mostrar el mapa de calor")
    else:
        st.info("No hay datos suficientes para generar el mapa de calor")
    
    st.markdown("---")
    
    # Distribución de métodos
    if not data['recommendations'].empty and 'method' in data['recommendations'].columns:
        st.subheader("📈 Distribución por Método de Similitud")
        method_counts = data['recommendations']['method'].value_counts()
        
        col1, col2 = st.columns(2)
        
        with col1:
            fig = px.pie(
                values=method_counts.values,
                names=method_counts.index,
                title="Recomendaciones por Método de CF"
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.dataframe(
                pd.DataFrame({
                    'Método': method_counts.index,
                    'Recomendaciones': method_counts.values
                }),
                use_container_width=True,
                hide_index=True
            )

# ============================================================================
# 6️⃣ EXPLORACIÓN DE DATOS
# ============================================================================
elif page == "6️⃣ Exploración de Datos":
    st.header("🔍 Exploración de Datos")
    st.markdown("---")
    
    # Explicación
    st.subheader("📚 ¿Qué muestra esta vista?")
    st.info("""
    Esta vista permite explorar el **dataset unificado** que combina todos los datos recolectados:
    - Comentarios de múltiples fuentes (TripAdvisor, Reddit, Twitter)
    - Eventos (Meetup, Eventbrite)
    - Análisis de emociones
    - Información de contexto
    
    **¿Por qué es importante?**
    - Transparencia: Permite auditar cada recomendación
    - Debugging: Identificar problemas en los datos
    - Análisis: Entender el comportamiento del sistema
    """)
    
    st.markdown("---")
    
    # Selección de dataset
    dataset_option = st.selectbox(
        "📊 Seleccionar dataset:",
        ["Recomendaciones Contextuales", "Recomendaciones Base", "Usuarios/Eventos", "Eventos"],
        key="dataset_select"
    )
    
    if dataset_option == "Recomendaciones Contextuales":
        df = data['contextual_recommendations']
    elif dataset_option == "Recomendaciones Base":
        df = data['recommendations']
    elif dataset_option == "Usuarios/Eventos":
        df = data['users_events']
    else:
        df = data['events']
    
    if df.empty:
        st.warning(f"⚠️ No hay datos disponibles para {dataset_option}")
    else:
        st.subheader(f"📋 Dataset: {dataset_option}")
        st.write(f"**Filas**: {len(df):,} | **Columnas**: {len(df.columns)}")
        
        # Filtros
        st.markdown("---")
        st.subheader("🔍 Filtros")
        
        filter_cols = st.columns(4)
        
        with filter_cols[0]:
            if 'user_id' in df.columns:
                selected_users = st.multiselect("👤 Usuario:", df['user_id'].unique(), key="filter_user")
            else:
                selected_users = []
        
        with filter_cols[1]:
            if 'item_id' in df.columns:
                selected_items = st.multiselect("📍 Lugar:", df['item_id'].unique()[:20], key="filter_item")
            else:
                selected_items = []
        
        with filter_cols[2]:
            if 'sentiment' in df.columns:
                selected_sentiments = st.multiselect("😊 Sentimiento:", df['sentiment'].unique(), key="filter_sentiment")
            else:
                selected_sentiments = []
        
        with filter_cols[3]:
            if 'method' in df.columns:
                selected_methods = st.multiselect("🔬 Método:", df['method'].unique(), key="filter_method")
            else:
                selected_methods = []
        
        # Aplicar filtros
        df_filtered = df.copy()
        
        if selected_users:
            df_filtered = df_filtered[df_filtered['user_id'].isin(selected_users)]
        
        if selected_items:
            df_filtered = df_filtered[df_filtered['item_id'].isin(selected_items)]
        
        if selected_sentiments:
            df_filtered = df_filtered[df_filtered['sentiment'].isin(selected_sentiments)]
        
        if selected_methods:
            df_filtered = df_filtered[df_filtered['method'].isin(selected_methods)]
        
        # Mostrar datos
        st.markdown("---")
        st.subheader("📊 Datos Filtrados")
        st.dataframe(df_filtered, use_container_width=True, height=400)
        
        # Descargar datos
        st.markdown("---")
        csv = df_filtered.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Descargar CSV",
            data=csv,
            file_name=f"{dataset_option.lower().replace(' ', '_')}_filtrado.csv",
            mime="text/csv",
            key="download_csv"
        )
        
        # Estadísticas del dataset filtrado
        st.markdown("---")
        st.subheader("📈 Estadísticas del Dataset Filtrado")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Filas Filtradas", len(df_filtered))
        
        with col2:
            if 'score' in df_filtered.columns or 'contextual_score' in df_filtered.columns:
                score_col = 'contextual_score' if 'contextual_score' in df_filtered.columns else 'score'
                avg_score = df_filtered[score_col].mean()
                st.metric("Score Promedio", f"{avg_score:.2f}")
        
        with col3:
            if 'user_id' in df_filtered.columns:
                unique_users = df_filtered['user_id'].nunique()
                st.metric("Usuarios Únicos", unique_users)

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: gray;'>
    Sistema de Recomendación Turística Cusco-Machu Picchu | 
    Powered by Collaborative Filtering, Emotion Analysis & Context Awareness
    </div>
    """,
    unsafe_allow_html=True
)
