"""
Aplicación Streamlit para Sistema de Recomendación Turística
=============================================================
Dashboard interactivo organizado en 6 bloques para exposición.
"""

import streamlit as st

# PyArrow no carga en este Windows: el Control de aplicaciones bloquea su DLL.
# Sin este reemplazo, st.dataframe tumba el dashboard al primer cuadro.
try:
    import pyarrow  # noqa: F401
except Exception:
    def _show_table(data, hide_index=False, **kwargs):
        if hasattr(data, "to_html"):
            st.markdown(data.to_html(index=not hide_index, escape=True), unsafe_allow_html=True)
        else:
            st.text(str(data))

    st.dataframe = _show_table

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

# El markdown de Streamlit trata el HTML indentado o con líneas en blanco como código.
_st_markdown = st.markdown


def _markdown(body, *args, **kwargs):
    if kwargs.get("unsafe_allow_html") and isinstance(body, str):
        body = "\n".join(line.lstrip() for line in body.splitlines() if line.strip())
    return _st_markdown(body, *args, **kwargs)


st.markdown = _markdown

st.markdown(
    """
    <style>
    .stApp { background: #f4f6fb; }
    [data-testid="stSidebar"] { background: #f7f8fc; border-right: 1px solid #e6e9f2; }
    [data-testid="stSidebar"] .stRadio label { font-weight: 600; }
    [data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer,
    [data-testid="stHeadingActionElements"], [data-testid="stHeadingAnchor"],
    .modebar { display: none !important; }
    .hero {
        position: relative; border-radius: 18px; overflow: hidden; min-height: 210px;
        background: #1d3557 center/cover no-repeat;
        color: white; padding: 28px 32px 24px; margin-bottom: 16px;
    }
    .hero h1 { margin: 0 0 4px; font-size: 34px; line-height: 1.1; }
    .hero h2 { margin: 0 0 8px; font-size: 22px; font-weight: 600; }
    .hero p { margin: 0; max-width: 640px; font-size: 15px; opacity: 0.95; }
    .pills { display: flex; gap: 8px; margin-top: 16px; flex-wrap: wrap; }
    .pill { background: rgba(255,255,255,0.18); border: 1px solid rgba(255,255,255,0.28);
            border-radius: 999px; padding: 6px 12px; font-size: 13px; }
    .quote { background: rgba(16,24,40,0.45); border-radius: 14px; padding: 14px 16px; max-width: 280px; }
    .metric-row { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 12px; margin: 8px 0 16px; }
    .metric { background: white; border-radius: 16px; padding: 14px 16px; border: 1px solid #e7ebf3; }
    .metric b { display: block; font-size: 28px; line-height: 1.1; }
    .metric span { color: #667085; font-size: 13px; }
    .panel { background: white; border: 1px solid #e7ebf3; border-radius: 16px; padding: 16px; height: 100%; }
    .panel h3 { margin: 0 0 8px; font-size: 18px; }
    .temp { font-size: 42px; font-weight: 700; margin: 0; }
    .cards { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
    .place { border: 1px solid #e7ebf3; border-radius: 16px; overflow: hidden; background: white; }
    .place .body { padding: 12px; }
    .place h4 { margin: 0 0 6px; font-size: 16px; }
    .tag { display: inline-block; background: #eef2ff; color: #3b4cca; border-radius: 999px;
           padding: 2px 8px; font-size: 12px; margin-right: 4px; }
    .score { font-weight: 700; margin: 8px 0 4px; }
    .page-hero { background: white; border: 1px solid #e7ebf3; border-radius: 18px; padding: 22px 24px; margin-bottom: 16px; }
    .page-hero h1 { margin: 0 0 6px; font-size: 28px; color: #1d2939; }
    .page-hero p { margin: 0; color: #667085; }
    .metric-row.cols-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .metric-row.cols-3 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    .metric-row.cols-4 { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    .stMarkdown table { width: 100%; border-collapse: collapse; background: white; }
    .stMarkdown th, .stMarkdown td { border-bottom: 1px solid #e7ebf3; padding: 6px 8px; text-align: left; font-size: 13px; vertical-align: top; }
    .footer-note { text-align: center; color: #667085; padding: 4px 0 18px; }
    @media (max-width: 1100px) {
        .metric-row, .metric-row.cols-2, .metric-row.cols-3, .metric-row.cols-4, .cards { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Importar módulos
try:
    from modules.emotions.emotion_analyzer import analyze_emotions
    from pandas_recommendation_engine import CollaborativeFilteringPandas
except ImportError as e:
    st.error(f"Error importando módulos: {e}")
    st.stop()

PAGES = {
    "inicio": "Vista Inicio",
    "recomendaciones": "Recomendación por Usuario",
    "emociones": "Análisis de Emociones",
    "estadisticas": "Estadísticas Generales",
    "datos": "Exploración de Datos",
    "metodologia": "Metodología",
}

if st.session_state.get("nav_page") == "clima":
    st.session_state.nav_page = "inicio"

st.sidebar.markdown("**Sistema de Recomendación Turística**")
st.sidebar.caption("Cusco - Machu Picchu")
page = st.sidebar.radio(
    "Navegación",
    list(PAGES.keys()),
    format_func=lambda key: PAGES[key],
    label_visibility="collapsed",
    key="nav_page",
)

# Cargar datos
def _data_version() -> float:
    """Cambia cuando se regeneran los CSV, para no mostrar recomendaciones viejas."""
    paths = [
        "data/final/pandas_contextual_recommendations.csv",
        "data/processed/pandas_users_events.csv",
        "data/processed/pandas_comments.csv",
        "data/processed/pandas_events.csv",
        "data/final/pandas_recommendation_output.csv",
    ]
    mtimes = [os.path.getmtime(path) for path in paths if os.path.exists(path)]
    return max(mtimes) if mtimes else 0.0


@st.cache_data
def load_data(_version: float):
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
    
    users_events_path = "data/processed/pandas_users_events.csv"
    if os.path.exists(users_events_path):
        users_events = pd.read_csv(users_events_path)
        if "source" in users_events.columns:
            source = users_events["source"].astype(str).str.lower()
            users_events = users_events[source.isin(["reddit", "twitter"])]
        data["users_events"] = users_events
    else:
        data["users_events"] = pd.DataFrame()

    events_path = "data/processed/pandas_events.csv"
    if os.path.exists(events_path):
        events = pd.read_csv(events_path)
        if "event_id" in events.columns:
            events = events[~events["event_id"].astype(str).str.startswith("sim_")]
        if "source" in events.columns:
            events = events[~events["source"].astype(str).str.lower().isin(["meetup", "eventbrite"])]
        data["events"] = events
    else:
        data["events"] = pd.DataFrame()

    interactions_path = "data/processed/pandas_real_place_interactions.csv"
    if os.path.exists(interactions_path):
        data["interactions"] = pd.read_csv(interactions_path)
    else:
        data["interactions"] = pd.DataFrame()
    
    return data


@st.cache_data
def emotion_counts(version: float):
    """Cuenta emociones en los comentarios reales ya filtrados."""
    counts = {"happiness": 0, "surprise": 0, "tiredness": 0, "disappointment": 0, "stress": 0, "none": 0}
    frame = data["users_events"]
    if frame.empty or "text" not in frame.columns:
        return counts
    for text in frame["text"].dropna().astype(str):
        emotion = analyze_emotions(text).get("dominant_emotion") or "none"
        counts[emotion] = counts.get(emotion, 0) + 1
    return counts


def go_to_recommendations():
    st.session_state.nav_page = "recomendaciones"


EMOTION_LABELS = {
    "happiness": "Felicidad",
    "surprise": "Sorpresa",
    "tiredness": "Cansancio",
    "disappointment": "Decepción",
    "stress": "Estrés",
    "none": "Sin emoción clara",
}

TAG_LABELS = {
    "historical": "Historia",
    "cultural": "Cultura",
    "hiking": "Aventura",
    "trekking": "Trekking",
    "outdoor": "Naturaleza",
    "panoramic_views": "Paisajes",
    "adventure": "Aventura",
    "museums": "Cultura",
    "short_walks": "Paseo",
    "relaxation": "Calma",
}


def page_banner(title, subtitle):
    import html
    st.markdown(
        f'<div class="page-hero"><h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p></div>',
        unsafe_allow_html=True,
    )


def metric_cards(items, columns=4):
    import html
    cells = []
    for value, label, hint in items:
        cells.append(
            f'<div class="metric"><b>{html.escape(str(value))}</b>'
            f'<span>{html.escape(label)}<br>{html.escape(hint)}</span></div>'
        )
    st.markdown(
        f'<div class="metric-row cols-{columns}">{"".join(cells)}</div>',
        unsafe_allow_html=True,
    )


def _cell_text(value):
    if isinstance(value, list):
        return "; ".join(str(part) for part in value if part)
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    return str(value).strip()


data = load_data(_data_version())

# ============================================================================
# 1️⃣ VISTA INICIO – RESUMEN GENERAL DEL SISTEMA
# ============================================================================
if page == "inicio":
    import html
    from modules.places.place_catalog import place_metadata

    comments = data["users_events"]
    recs = data["contextual_recommendations"]
    total_comments = len(comments) if not comments.empty else 0
    total_users = comments["user_id"].nunique() if not comments.empty and "user_id" in comments.columns else 0
    total_places = recs["item_name"].nunique() if not recs.empty and "item_name" in recs.columns else 0
    total_recs = len(recs) if not recs.empty else 0

    emotions = emotion_counts(_data_version())
    n_emotions = sum(1 for key, value in emotions.items() if key != "none" and value)

    hero = "https://upload.wikimedia.org/wikipedia/commons/thumb/e/eb/Machu_Picchu%2C_Peru.jpg/1280px-Machu_Picchu%2C_Peru.jpg"
    st.markdown(
        f"""
        <div class="hero" style="background-image: linear-gradient(90deg, rgba(12,24,48,0.72), rgba(12,24,48,0.28)), url('{hero}');">
          <h1>Sistema de Recomendación Turística</h1>
          <h2>Cusco - Machu Picchu</h2>
          <p>Recomendaciones turísticas personalizadas mediante filtrado colaborativo y análisis de emociones sobre comentarios reales.</p>
          <div class="pills">
            <span class="pill">Datos reales</span>
            <span class="pill">Reddit · Twitter</span>
          </div>
        </div>
        <div class="metric-row">
          <div class="metric"><b>{total_comments:,}</b><span>Comentarios analizados<br>Reddit y Twitter</span></div>
          <div class="metric"><b>{total_users:,}</b><span>Usuarios identificados<br>Perfiles con texto real</span></div>
          <div class="metric"><b>{total_places}</b><span>Destinos evaluados<br>Catálogo de Cusco</span></div>
          <div class="metric"><b>{total_recs}</b><span>Recomendaciones generadas<br>Personalizadas</span></div>
          <div class="metric"><b>{n_emotions}</b><span>Emociones detectadas<br>Felicidad, sorpresa, cansancio…</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    metadata = place_metadata()
    tag_labels = {
        "historical": "Historia",
        "cultural": "Cultura",
        "hiking": "Aventura",
        "trekking": "Trekking",
        "outdoor": "Naturaleza",
        "panoramic_views": "Paisajes",
        "adventure": "Aventura",
        "museums": "Cultura",
        "short_walks": "Paseo",
        "relaxation": "Calma",
    }
    cards_html = ""
    if not recs.empty and "item_name" in recs.columns:
        grouped = (
            recs.groupby("item_name", as_index=False)
            .agg(base_score=("base_score", "mean"), contextual_score=("contextual_score", "mean"),
                 context_adjustment=("context_adjustment", "mean"))
            .sort_values("contextual_score", ascending=False)
            .head(4)
        )
        pieces = []
        for rank, row in enumerate(grouped.itertuples(index=False), start=1):
            info = metadata.get(row.item_name, {})
            labels = []
            for tag in str(info.get("tags", "")).split(","):
                label = tag_labels.get(tag.strip())
                if label and label not in labels:
                    labels.append(label)
            tags = "".join(f'<span class="tag">{html.escape(label)}</span>' for label in labels[:2])
            pieces.append(
                f"""
                <div class="place">
                  <div class="body">
                    <h4>{rank}. {html.escape(str(row.item_name))}</h4>
                    {tags}
                    <p class="score">{row.contextual_score:.2f} / 5</p>
                    <p>Score base {row.base_score:.2f}<br>Ajuste {row.context_adjustment:+.2f}</p>
                  </div>
                </div>
                """
            )
        cards_html = "".join(pieces)

    st.markdown("<div class='panel'><h3>Recomendaciones destacadas</h3>", unsafe_allow_html=True)
    st.markdown(f"<div class='cards'>{cards_html}</div></div>", unsafe_allow_html=True)
    if st.button("Ver todas", on_click=go_to_recommendations):
        pass

# ============================================================================
# 2️⃣ RECOMENDACIÓN POR USUARIO
# ============================================================================
elif page == "recomendaciones":
    import html
    from modules.places.place_catalog import place_metadata

    page_banner(
        "Recomendación por usuario",
        "Lugares que esta persona todavía no mencionó, a partir de comentarios reales de Reddit y Twitter.",
    )
    recs = data["contextual_recommendations"]
    interactions = data["interactions"]
    if recs.empty:
        st.info("No hay recomendaciones contextuales. Genera el archivo con py -3 pandas_contextual_recommendation_engine.py")
    else:
        users = sorted(recs["user_id"].dropna().astype(str).unique())
        selected = st.selectbox("Usuario", users, key="user_select")
        user_recs = recs[recs["user_id"].astype(str) == selected].sort_values(
            "contextual_score", ascending=False
        )
        mentioned = []
        if not interactions.empty and "user_id" in interactions.columns:
            mentioned = sorted(
                interactions.loc[interactions["user_id"].astype(str) == selected, "item_id"]
                .dropna()
                .astype(str)
                .unique()
            )
        emotion_key = ""
        if "user_emotion" in user_recs.columns and user_recs["user_emotion"].notna().any():
            emotion_key = str(user_recs["user_emotion"].dropna().iloc[0])
        emotion_label = EMOTION_LABELS.get(emotion_key, emotion_key or "Sin emoción clara")
        avg = float(user_recs["contextual_score"].mean()) if not user_recs.empty else 0.0
        metric_cards([
            (len(user_recs), "Recomendaciones", "Lugares que aún no nombró"),
            (f"{avg:.2f}", "Score promedio", "Escala de votos, de 1 a 5"),
            (emotion_label, "Emoción del texto", "Diccionario sobre sus comentarios"),
            (len(mentioned), "Lugares ya mencionados", "Quedan fuera de la lista"),
        ])
        if mentioned:
            tags = " ".join(f'<span class="tag">{html.escape(place)}</span>' for place in mentioned)
            st.markdown(
                f'<div class="panel"><h3>Ya habló de estos lugares</h3><p>{tags}</p></div>',
                unsafe_allow_html=True,
            )

        metadata = place_metadata()
        pieces = []
        for rank, row in enumerate(user_recs.itertuples(index=False), start=1):
            name = str(getattr(row, "item_name", "") or getattr(row, "item_id", ""))
            info = metadata.get(name, {})
            labels = []
            for tag in str(info.get("tags", "")).split(","):
                label = TAG_LABELS.get(tag.strip())
                if label and label not in labels:
                    labels.append(label)
            tags = "".join(f'<span class="tag">{html.escape(label)}</span>' for label in labels[:2])
            base = float(getattr(row, "base_score", 0) or 0)
            final = float(getattr(row, "contextual_score", 0) or 0)
            adjust = float(getattr(row, "context_adjustment", 0) or 0)
            pieces.append(
                f"""
                <div class="place">
                  <div class="body">
                    <h4>{rank}. {html.escape(name)}</h4>
                    {tags}
                    <p class="score">{final:.2f} / 5</p>
                    <p>Score base {base:.2f}<br>Ajuste {adjust:+.2f}</p>
                  </div>
                </div>
                """
            )
        st.markdown(
            f'<div class="panel" style="margin-top:12px"><h3>Destinos sugeridos</h3><div class="cards">{"".join(pieces)}</div></div>',
            unsafe_allow_html=True,
        )

        top = user_recs.iloc[0]
        reason = _cell_text(top.get("context_reasons"))
        for key, label in EMOTION_LABELS.items():
            reason = reason.replace(f"({key})", f"({label})")
        if reason:
            st.markdown(
                f"""
                <div class="panel" style="margin-top:12px">
                  <h3>{html.escape(str(top.get("item_name", "")))}</h3>
                  <p>{html.escape(reason)}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

# ============================================================================
# 3️⃣ ANÁLISIS DE EMOCIONES
# ============================================================================
elif page == "emociones":
    page_banner(
        "Análisis de emociones",
        "Felicidad, sorpresa, cansancio, decepción y estrés en los comentarios reales.",
    )
    counts = emotion_counts(_data_version())
    total = sum(counts.values())
    detected = {key: value for key, value in counts.items() if key != "none" and value}
    metric_cards([
        (f"{counts.get(key, 0):,}", EMOTION_LABELS[key], "Comentarios")
        for key in ("happiness", "surprise", "tiredness", "disappointment", "stress", "none")
    ], columns=3)

    st.markdown('<div class="panel"><h3>Emociones detectadas</h3>', unsafe_allow_html=True)
    if detected:
        fig = go.Figure(go.Pie(
            labels=[EMOTION_LABELS.get(key, key) for key in detected],
            values=list(detected.values()),
            hole=0.62,
            marker_colors=["#f5b942", "#7c6cf0", "#5aa7e8", "#e06b6b", "#e08a4f"][:len(detected)],
        ))
        fig.update_layout(height=300, margin=dict(l=8, r=8, t=8, b=8), showlegend=True)
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    else:
        st.info("Ningún comentario activa el diccionario.")
    st.caption(f"{counts.get('none', 0):,} de {total:,} comentarios quedan fuera del gráfico.")
    st.markdown("</div>", unsafe_allow_html=True)

# ============================================================================
# 5️⃣ ESTADÍSTICAS GENERALES
# ============================================================================
elif page == "estadisticas":
    page_banner(
        "Estadísticas generales",
        "Conteos de comentarios, menciones de lugares y similitud entre quienes recibieron una recomendación.",
    )
    comments = data["users_events"]
    interactions = data["interactions"]
    recs = data["contextual_recommendations"]
    total_comments = len(comments) if not comments.empty else 0
    reddit = int((comments["source"].astype(str).str.lower() == "reddit").sum()) if not comments.empty and "source" in comments.columns else 0
    twitter = int((comments["source"].astype(str).str.lower() == "twitter").sum()) if not comments.empty and "source" in comments.columns else 0
    n_places = interactions["item_id"].nunique() if not interactions.empty else 0
    n_recs = len(recs) if not recs.empty else 0
    one_place = 0
    multi_place = 0
    if not interactions.empty:
        per_user = interactions.groupby("user_id")["item_id"].nunique()
        one_place = int((per_user == 1).sum())
        multi_place = int((per_user >= 2).sum())
    metric_cards([
        (f"{total_comments:,}", "Comentarios", f"Reddit {reddit:,} · Twitter {twitter:,}"),
        (f"{len(interactions):,}" if not interactions.empty else "0", "Menciones de lugar", "Un texto puede nombrar varios"),
        (n_places, "Lugares del catálogo", "Nombrados en los textos"),
        (n_recs, "Recomendaciones", f"{multi_place} usuarios con 2 lugares o más"),
    ])

    st.markdown('<div class="panel"><h3>Menciones por lugar</h3>', unsafe_allow_html=True)
    if interactions.empty:
        st.info("No hay interacciones usuario-lugar.")
    else:
        mention_counts = interactions.groupby("item_id").size().sort_values(ascending=False)
        fig = go.Figure(go.Bar(
            x=mention_counts.values,
            y=mention_counts.index.astype(str),
            orientation="h",
            marker_color="#3b4cca",
        ))
        fig.update_layout(
            height=420,
            margin=dict(l=8, r=8, t=8, b=8),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis_title="Menciones en comentarios",
            yaxis=dict(autorange="reversed"),
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        st.caption(f"{one_place:,} usuarios nombraron un solo lugar.")
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="panel" style="margin-top:12px"><h3>Similitud entre usuarios con recomendación</h3>', unsafe_allow_html=True)
    similarity = None
    if not recs.empty and not interactions.empty:
        user_ids = recs["user_id"].dropna().astype(str).unique().tolist()
        subset = interactions[interactions["user_id"].astype(str).isin(user_ids)]
        if subset["user_id"].nunique() >= 2:
            pivot = subset.pivot_table(index="user_id", columns="item_id", values="rating", aggfunc="mean").fillna(0.0)
            matrix = pivot.to_numpy(dtype=float)
            norms = np.linalg.norm(matrix, axis=1, keepdims=True)
            norms[norms == 0] = 1.0
            values = (matrix @ matrix.T) / (norms @ norms.T)
            similarity = pd.DataFrame(values, index=pivot.index.astype(str), columns=pivot.index.astype(str))
    if similarity is None:
        st.info("Hacen falta al menos dos usuarios con lugares en común para calcular la similitud.")
    else:
        fig = go.Figure(go.Heatmap(
            z=similarity.values,
            x=similarity.columns.tolist(),
            y=similarity.index.tolist(),
            colorscale="Blues",
            zmin=0,
            zmax=1,
            hovertemplate="%{y} · %{x}: %{z:.2f}<extra></extra>",
        ))
        fig.update_layout(
            height=max(360, 28 * len(similarity)),
            margin=dict(l=8, r=8, t=8, b=8),
            paper_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        st.caption("Coseno calculado con las notas de los lugares que cada usuario mencionó.")
    st.markdown("</div>", unsafe_allow_html=True)

# ============================================================================
# 6️⃣ EXPLORACIÓN DE DATOS
# ============================================================================
elif page == "datos":
    page_banner(
        "Exploración de datos",
        "Comentarios de Reddit y Twitter, menciones de lugares y recomendaciones contextuales.",
    )
    comments = data["users_events"]
    interactions = data["interactions"]
    recs = data["contextual_recommendations"]
    options = {
        "Comentarios reales": comments,
        "Interacciones usuario-lugar": interactions,
        "Recomendaciones contextuales": recs,
    }
    choice = st.selectbox("Conjunto", list(options.keys()), key="dataset_choice")
    frame = options[choice]
    if frame.empty:
        st.info("Este conjunto está vacío.")
    else:
        view = frame.copy().dropna(axis=1, how="all")
        if choice == "Comentarios reales" and "item_id" in view.columns:
            view = view.rename(columns={"item_id": "id_comentario"})
        filters = st.columns(3)
        with filters[0]:
            user_query = st.text_input("Usuario contiene", key="filter_user")
        with filters[1]:
            text_query = st.text_input("Texto contiene", key="filter_text")
        with filters[2]:
            place_options = []
            place_column = None
            if choice == "Interacciones usuario-lugar" and "item_id" in view.columns:
                place_column = "item_id"
                place_options = sorted(view["item_id"].dropna().astype(str).unique())
            elif choice == "Recomendaciones contextuales" and "item_name" in view.columns:
                place_column = "item_name"
                place_options = sorted(view["item_name"].dropna().astype(str).unique())
            selected_place = st.selectbox("Lugar", ["Todos"] + place_options, key="filter_place") if place_options else "Todos"
        if "source" in view.columns:
            sources = ["Todas"] + sorted(view["source"].dropna().astype(str).unique())
            selected_source = st.selectbox("Fuente", sources, key="filter_source")
        else:
            selected_source = "Todas"
        if "sentiment" in view.columns:
            sentiments = ["Todos"] + sorted(view["sentiment"].dropna().astype(str).unique())
            selected_sentiment = st.selectbox("Sentimiento", sentiments, key="filter_sentiment")
        else:
            selected_sentiment = "Todos"

        filtered = view
        if user_query and "user_id" in filtered.columns:
            filtered = filtered[filtered["user_id"].astype(str).str.contains(user_query, case=False, na=False)]
        if text_query and "text" in filtered.columns:
            filtered = filtered[filtered["text"].astype(str).str.contains(text_query, case=False, na=False)]
        if selected_place != "Todos" and place_column:
            filtered = filtered[filtered[place_column].astype(str) == selected_place]
        if selected_source != "Todas" and "source" in filtered.columns:
            filtered = filtered[filtered["source"].astype(str) == selected_source]
        if selected_sentiment != "Todos" and "sentiment" in filtered.columns:
            filtered = filtered[filtered["sentiment"].astype(str) == selected_sentiment]

        if choice == "Comentarios reales":
            third_value = filtered["source"].nunique() if "source" in filtered.columns else "—"
            third_label = "Fuentes"
            third_hint = "Reddit y Twitter"
        elif "item_name" in filtered.columns:
            third_value = filtered["item_name"].nunique()
            third_label = "Lugares"
            third_hint = "Nombre del catálogo"
        elif "item_id" in filtered.columns:
            third_value = filtered["item_id"].nunique()
            third_label = "Lugares"
            third_hint = "Nombre del catálogo"
        else:
            third_value = "—"
            third_label = "Lugares"
            third_hint = "Sin columna de lugar"
        metric_cards([
            (f"{len(filtered):,}", "Filas del filtro", choice),
            (filtered["user_id"].nunique() if "user_id" in filtered.columns else "—", "Usuarios", "Dentro del filtro"),
            (third_value, third_label, third_hint),
        ], columns=3)
        visible = {
            "Comentarios reales": ["user_id", "source", "text", "sentiment", "created_at"],
            "Interacciones usuario-lugar": ["user_id", "item_id", "rating", "text", "source", "sentiment"],
            "Recomendaciones contextuales": [
                "user_id", "item_name", "base_score", "contextual_score",
                "context_adjustment", "user_emotion", "context_reasons",
            ],
        }
        labels = {
            "user_id": "usuario",
            "source": "fuente",
            "text": "texto",
            "sentiment": "sentimiento",
            "created_at": "fecha",
            "item_id": "lugar",
            "item_name": "lugar",
            "rating": "nota",
            "base_score": "score base",
            "contextual_score": "score final",
            "context_adjustment": "ajuste",
            "user_emotion": "emoción",
            "context_reasons": "motivo",
        }
        columns = [column for column in visible.get(choice, []) if column in filtered.columns]
        shown_frame = filtered[columns].rename(columns=labels)
        preview = shown_frame.head(40).copy()
        if "texto" in preview.columns:
            preview["texto"] = preview["texto"].astype(str).str.slice(0, 180)
        shown = len(preview)
        total_rows = len(shown_frame)
        st.markdown(
            f'<div class="panel"><h3>Datos reales ({shown:,} de {total_rows:,})</h3>',
            unsafe_allow_html=True,
        )
        st.dataframe(preview, use_container_width=True, hide_index=True)
        st.markdown("</div>", unsafe_allow_html=True)
        st.download_button(
            "Descargar filtro",
            shown_frame.to_csv(index=False).encode("utf-8"),
            file_name="filtro_datos_reales.csv",
            mime="text/csv",
        )

# ============================================================================
# 7️⃣ METODOLOGÍA
# ============================================================================
elif page == "metodologia":
    import html
    from modules.places.place_catalog import PLACE_CATALOG

    comments = data["users_events"]
    interactions = data["interactions"]
    recs = data["contextual_recommendations"]
    multi = 0
    if not interactions.empty:
        multi = int((interactions.groupby("user_id")["item_id"].nunique() >= 2).sum())
    page_banner(
        "Metodología",
        "Reddit y Twitter, lugares leídos del texto, filtrado colaborativo y ajuste por emoción.",
    )
    metric_cards([
        (f"{len(comments):,}" if not comments.empty else "0", "Comentarios", "Reddit y Twitter"),
        (f"{len(interactions):,}" if not interactions.empty else "0", "Interacciones", f"{len(PLACE_CATALOG)} lugares en el catálogo"),
        (multi, "Usuarios comparables", "Nombraron 2 lugares o más"),
        (len(recs) if not recs.empty else 0, "Recomendaciones", "Coseno, sin ítems inventados"),
    ])
    steps = [
        ("1. Recolección", "Se guardan comentarios de Reddit y Twitter. TripAdvisor no aportó reseñas y los eventos de Meetup y Eventbrite estaban simulados, así que no entran."),
        ("2. Lugar", "Un comentario pasa a la matriz solo si nombra un lugar del catálogo de Cusco. El ítem es ese nombre, no el identificador del comentario."),
        ("3. Nota", "La nota sale de los votos del texto, en una escala logarítmica de 1 a 5. No hay estrellas de hotel ni de tour."),
        ("4. Emoción", "Un diccionario en español e inglés marca felicidad, sorpresa, cansancio, decepción o estrés. La mayoría de textos no activa ninguna palabra."),
        ("5. Filtrado", "La similitud es coseno entre usuarios que comparten al menos un lugar. Se recomienda un destino que la persona todavía no mencionó."),
    ]
    blocks = []
    for title, body in steps:
        blocks.append(f'<div class="panel"><h3>{html.escape(title)}</h3><p>{html.escape(body)}</p></div>')
    st.markdown(f'<div class="cards" style="grid-template-columns: repeat(3, minmax(0, 1fr));">{"".join(blocks)}</div>', unsafe_allow_html=True)
