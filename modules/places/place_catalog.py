"""
Catálogo de lugares de Cusco.
Resuelve el ítem de una recomendación desde el texto real del comentario.
"""

import re
from typing import Any, Dict, List

import pandas as pd

# Frases largas primero para que "Machu Picchu" no se parta en otro nombre.
PLACE_CATALOG: List[Dict[str, Any]] = [
    {
        "name": "Machu Picchu",
        "patterns": [r"machu\s*picchu", r"machu\s*pichu"],
        "tags": "hiking,trekking,outdoor,panoramic_views,historical",
        "type": "outdoor",
    },
    {
        "name": "Montaña de Colores",
        "patterns": [r"rainbow\s+mountain", r"monta[nñ]a\s+de\s+colores", r"vinicunca"],
        "tags": "hiking,trekking,adventure,outdoor,panoramic_views",
        "type": "outdoor",
    },
    {
        "name": "Valle Sagrado",
        "patterns": [r"sacred\s+valley", r"valle\s+sagrado"],
        "tags": "outdoor,tour,panoramic_views,cultural",
        "type": "outdoor",
    },
    {
        "name": "Camino Inca",
        "patterns": [r"inca\s+trail", r"camino\s+inca"],
        "tags": "hiking,trekking,adventure,outdoor",
        "type": "outdoor",
    },
    {
        "name": "Aguas Calientes",
        "patterns": [r"aguas\s+calientes"],
        "tags": "short_walks,relaxation,town",
        "type": "town",
    },
    {
        "name": "Ollantaytambo",
        "patterns": [r"ollantaytambo"],
        "tags": "historical,cultural,outdoor",
        "type": "cultural",
    },
    {
        "name": "Sacsayhuamán",
        "patterns": [r"sacsayhuam[aá]n", r"saqsayhuam[aá]n"],
        "tags": "historical,outdoor,hiking",
        "type": "outdoor",
    },
    {
        "name": "Cusco",
        "patterns": [r"\bcusco\b", r"\bcuzco\b"],
        "tags": "cultural,historical,museums,short_walks",
        "type": "cultural",
    },
    {
        "name": "Pisac",
        "patterns": [r"\bpisac\b", r"\bpisaq\b"],
        "tags": "cultural,outdoor,historical",
        "type": "cultural",
    },
    {
        "name": "Moray",
        "patterns": [r"\bmoray\b"],
        "tags": "outdoor,historical",
        "type": "outdoor",
    },
    {
        "name": "Maras",
        "patterns": [r"\bmaras\b", r"salineras"],
        "tags": "outdoor,panoramic_views",
        "type": "outdoor",
    },
]

_COMPILED = [
    (place["name"], [re.compile(pattern, re.IGNORECASE) for pattern in place["patterns"]])
    for place in PLACE_CATALOG
]

SIMULATED_USERNAMES = frozenset({
    "traveler_john",
    "adventure_seeker",
    "world_explorer",
    "culture_lover",
    "history_buff",
    "nature_enthusiast",
    "photography_fan",
})

_IGNORED_USERS = frozenset({"", "none", "nan", "[deleted]", "anonymous", "deleted"})


def extract_places(text: str) -> List[str]:
    """Devuelve los lugares del catálogo mencionados en el texto, sin repetir."""
    if not text or not isinstance(text, str):
        return []

    found = []
    for name, patterns in _COMPILED:
        if any(pattern.search(text) for pattern in patterns):
            found.append(name)
    return found


def place_metadata() -> Dict[str, Dict[str, Any]]:
    """Metadatos por nombre canónico, para el ajuste de contexto."""
    return {place["name"]: place for place in PLACE_CATALOG}


def votes_to_rating(score: float) -> float:
    """Lleva votos de Reddit a una nota de 1 a 5. Cero votos queda en 3."""
    import math

    try:
        value = float(score)
    except (TypeError, ValueError):
        return 3.0
    if value != value or value <= 0:
        return 3.0
    rating = 1.0 + 4.0 * (math.log1p(value) / math.log1p(100.0))
    return max(1.0, min(5.0, rating))


def interactions_from_comments(df: pd.DataFrame) -> pd.DataFrame:
    """
    Convierte comentarios reales en interacciones usuario-lugar.

    Un comentario que nombra dos sitios genera dos filas. Si no nombra
    ningún lugar del catálogo, no entra a la matriz.
    """
    rows = []
    for record in df.to_dict(orient="records"):
        username = str(record.get("username") or record.get("user_id") or "").strip()
        if username.lower() in _IGNORED_USERS or username in SIMULATED_USERNAMES:
            continue

        text = str(record.get("text") or record.get("review_text") or "")
        places = extract_places(text)
        if not places:
            continue

        raw_rating = record.get("rating")
        try:
            rating = float(raw_rating)
        except (TypeError, ValueError):
            rating = float("nan")
        if rating != rating or rating <= 0 or rating > 5:
            rating = votes_to_rating(record.get("score", 0))

        for place in places:
            rows.append({
                "user_id": username,
                "item_id": place,
                "rating": rating,
                "text": text,
                "source": record.get("source", ""),
                "sentiment": record.get("sentiment", ""),
                "sentiment_score": record.get("sentiment_score", 0.0),
            })

    return pd.DataFrame(rows)
