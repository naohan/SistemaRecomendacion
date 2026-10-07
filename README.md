# Sistema de recomendación turística

Recomendador de destinos de Cusco y Machu Picchu. Parte de comentarios reales de Reddit y Twitter, reconoce el lugar nombrado en el texto y sugiere sitios que esa persona todavía no mencionó.

## Cómo funciona

1. **Recolección.** `pandas_users_events_pipeline.py` guarda comentarios de Reddit y Twitter.
2. **Lugares.** Un comentario entra a la matriz solo si nombra un sitio del catálogo. El ítem es ese nombre, no el identificador del comentario.
3. **Nota.** Los votos del texto se convierten a una escala de 1 a 5. No hay estrellas de hotel ni de tour.
4. **Recomendación.** `pandas_contextual_recommendation_engine.py` compara usuarios con similitud coseno y ajusta el score según la emoción del texto.
5. **Tablero.** `streamlit_app.py` muestra inicio, recomendaciones, emociones, estadísticas, exploración de datos y metodología.

TripAdvisor no aportó reseñas. Los eventos de Meetup y Eventbrite estaban simulados, así que el pipeline de pandas no los usa.

## Catálogo

Machu Picchu, Cusco, Valle Sagrado, Ollantaytambo, Aguas Calientes, Pisac, Moray, Maras, Sacsayhuamán, Montaña de Colores y Camino Inca.

## Requisitos

Python 3.10 o superior.

```bash
py -3 -m pip install -r requirements.txt
```

## Ejecución

Desde la carpeta `SistemaRecomendacion`:

```bash
py -3 pandas_users_events_pipeline.py
py -3 pandas_contextual_recommendation_engine.py
py -3 -m streamlit run streamlit_app.py
```

El tablero queda en `http://localhost:8501`.

Si los CSV ya existen, basta con el último comando.

## Datos

| Archivo | Contenido |
| --- | --- |
| `data/processed/pandas_comments.csv` | Comentarios recolectados |
| `data/processed/pandas_users_events.csv` | Usuarios y textos de Reddit y Twitter |
| `data/processed/pandas_real_place_interactions.csv` | Pares usuario–lugar |
| `data/final/pandas_contextual_recommendations.csv` | Recomendaciones con score y emoción |

## Variables de entorno

Copia las claves a un archivo `.env` en esta carpeta. No las dejes en el código.

| Variable | Uso |
| --- | --- |
| `TWITTER_BEARER_TOKEN` | Recolectar publicaciones de Twitter |
| `OPENWEATHER_API_KEY` | Ajuste por clima. Sin esta clave el score no recibe temperatura |

El dashboard funciona con los CSV ya generados aunque esas variables no estén definidas.

## Estructura

```
streamlit_app.py
pandas_users_events_pipeline.py
pandas_contextual_recommendation_engine.py
pandas_recommendation_engine.py
modules/places/          catálogo y extracción de lugares
modules/emotions/        diccionario de emociones
modules/scrapers/        Reddit y Twitter
data/processed/          comentarios e interacciones
data/final/              recomendaciones
```

Hay scripts de Spark (`spark_*.py`) como alternativa. El tablero usa el camino de pandas.
