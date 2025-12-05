# 📋 Pasos de Funcionamiento del Sistema

## 🎯 Resumen Rápido

El sistema funciona en **3 pasos principales**:
1. **Recolectar datos** (usuarios, comentarios, eventos)
2. **Generar recomendaciones** (con emociones y contexto)
3. **Visualizar** (dashboard Streamlit)

---

## 📝 Paso a Paso Detallado

### **PASO 1: Recolectar Datos** 🔄

**Comando:**
```bash
python pandas_users_events_pipeline.py
```

**¿Qué hace?**
- Recolecta datos de **TripAdvisor** (con fallback a datos simulados)
- Recolecta datos de **Reddit**
- Recolecta datos de **Twitter**
- Recolecta eventos de **Meetup** (con fallback)
- Recolecta eventos de **Eventbrite** (con fallback)
- Obtiene información de **Wikipedia** para lugares clave
- Analiza sentimientos de los comentarios
- Guarda todo en CSV/Parquet

**Archivos generados:**
- `data/processed/pandas_users_events.csv`
- `data/processed/pandas_events.csv`
- `data/processed/pandas_comments.csv`
- `data/processed/pandas_users.csv`

**Tiempo estimado:** 5-10 minutos (depende de APIs)

**Salida esperada:**
```
✓ 5000+ comentarios procesados
✓ 2500+ usuarios únicos identificados
✓ 26 eventos procesados
✓ 13 descripciones de Wikipedia obtenidas
```

---

### **PASO 2: Generar Recomendaciones** 🎯

**Comando:**
```bash
python pandas_contextual_recommendation_engine.py
```

**¿Qué hace?**
- Carga los datos del Paso 1
- Construye matriz usuario-item (Collaborative Filtering)
- Analiza emociones de usuarios
- Obtiene contexto meteorológico
- Genera recomendaciones contextualizadas
- Aplica reglas inteligentes (emociones + clima + accesibilidad)
- Guarda recomendaciones finales

**Archivos generados:**
- `data/final/pandas_contextual_recommendations.csv`

**Tiempo estimado:** 2-5 minutos

**Salida esperada:**
```
✓ Matriz construida: 2500 usuarios, 4735 items
✓ Emoción dominante detectada para cada usuario
✓ Recomendaciones contextualizadas generadas
✓ 100+ recomendaciones guardadas
```

---

### **PASO 3: Visualizar en Streamlit** 📊

**Comando:**
```bash
streamlit run streamlit_app.py
```

**¿Qué hace?**
- Abre dashboard interactivo en el navegador
- Carga todos los datos generados
- Muestra 6 vistas diferentes:
  1. Vista Inicio
  2. Recomendación por Usuario
  3. Análisis de Emociones
  4. Contexto Meteorológico
  5. Estadísticas Generales
  6. Exploración de Datos

**URL:** `http://localhost:8501`

**Tiempo estimado:** Inmediato (se abre automáticamente)

---

## 🔄 Flujo Completo del Sistema

```
┌─────────────────────────────────────────────────────────┐
│  PASO 1: RECOLECCIÓN DE DATOS                          │
│  python pandas_users_events_pipeline.py               │
├─────────────────────────────────────────────────────────┤
│  • TripAdvisor → Comentarios                          │
│  • Reddit → Posts y comentarios                       │
│  • Twitter → Tweets                                   │
│  • Meetup → Eventos                                   │
│  • Eventbrite → Eventos                              │
│  • Wikipedia → Descripciones de lugares               │
│  • Análisis de sentimientos                           │
│  ↓                                                     │
│  Archivos CSV generados                               │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│  PASO 2: GENERACIÓN DE RECOMENDACIONES                │
│  python pandas_contextual_recommendation_engine.py     │
├─────────────────────────────────────────────────────────┤
│  • Carga datos del Paso 1                             │
│  • Construye matriz usuario-item (CF)                 │
│  • Analiza emociones de usuarios                      │
│  • Obtiene contexto meteorológico                     │
│  • Genera recomendaciones base (CF)                   │
│  • Aplica ajustes contextuales                        │
│  ↓                                                     │
│  Recomendaciones contextualizadas                     │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│  PASO 3: VISUALIZACIÓN                                 │
│  streamlit run streamlit_app.py                       │
├─────────────────────────────────────────────────────────┤
│  • Dashboard interactivo                              │
│  • 6 vistas diferentes                                │
│  • Gráficos y estadísticas                            │
│  • Filtros y exploración                              │
└─────────────────────────────────────────────────────────┘
```

---

## ⚙️ Configuración Inicial (Solo Primera Vez)

### 1. Instalar Dependencias

```bash
pip install -r requirements.txt
```

### 2. Configurar Variables de Entorno

Crear archivo `.env` en la raíz del proyecto:

```env
OPENWEATHER_API_KEY=tu_api_key_aqui
TWITTER_BEARER_TOKEN=tu_bearer_token_aqui
```

**Nota:** Las APIs tienen fallbacks, así que el sistema funcionará incluso sin todas las keys.

---

## 🔍 Verificación de Pasos

### ¿Cómo saber si el Paso 1 funcionó?

```bash
# Verificar archivos generados
ls data/processed/

# Deberías ver:
# - pandas_users_events.csv
# - pandas_events.csv
# - pandas_comments.csv
# - pandas_users.csv
```

### ¿Cómo saber si el Paso 2 funcionó?

```bash
# Verificar archivo de recomendaciones
ls data/final/

# Deberías ver:
# - pandas_contextual_recommendations.csv
```

### ¿Cómo saber si el Paso 3 funciona?

- El navegador se abre automáticamente
- Verás el dashboard con 6 vistas en el sidebar
- Los datos se cargan automáticamente

---

## 🚨 Solución de Problemas

### Error: "No se encontró pandas_users_events.csv"

**Solución:** Ejecutar primero el Paso 1
```bash
python pandas_users_events_pipeline.py
```

### Error: "No hay recomendaciones disponibles"

**Solución:** Ejecutar el Paso 2
```bash
python pandas_contextual_recommendation_engine.py
```

### Error: "ModuleNotFoundError: No module named 'streamlit'"

**Solución:** Instalar dependencias
```bash
pip install streamlit plotly
```

### Error: "OpenWeather API key no configurada"

**Solución:** Agregar al `.env` o continuar (tiene fallback)

---

## 📊 Orden de Ejecución Recomendado

### Primera Vez (Setup Completo)

```bash
# 1. Instalar dependencias
pip install -r requirements.txt

# 2. Configurar .env (opcional)
# Editar .env con tus API keys

# 3. Recolectar datos
python pandas_users_events_pipeline.py

# 4. Generar recomendaciones
python pandas_contextual_recommendation_engine.py

# 5. Visualizar
streamlit run streamlit_app.py
```

### Uso Diario (Solo Visualización)

Si ya tienes los datos generados:

```bash
# Solo ejecutar Streamlit
streamlit run streamlit_app.py
```

### Actualizar Datos

Si quieres recolectar datos nuevos:

```bash
# 1. Recolectar datos nuevos
python pandas_users_events_pipeline.py

# 2. Regenerar recomendaciones
python pandas_contextual_recommendation_engine.py

# 3. Visualizar (se actualiza automáticamente)
streamlit run streamlit_app.py
```

---

## ⏱️ Tiempos Estimados

| Paso | Tiempo | Frecuencia |
|------|--------|------------|
| Paso 1: Recolección | 5-10 min | Diario/Semanal |
| Paso 2: Recomendaciones | 2-5 min | Diario/Semanal |
| Paso 3: Visualización | Inmediato | Cada vez que uses |

**Total:** ~10-15 minutos para setup completo

---

## 📝 Checklist de Ejecución

### Antes de Empezar
- [ ] Dependencias instaladas (`pip install -r requirements.txt`)
- [ ] Archivo `.env` configurado (opcional)
- [ ] Directorio `data/` existe

### Paso 1: Recolección
- [ ] Ejecutar `pandas_users_events_pipeline.py`
- [ ] Verificar que se generaron archivos CSV
- [ ] Verificar que hay datos (comentarios > 0)

### Paso 2: Recomendaciones
- [ ] Ejecutar `pandas_contextual_recommendation_engine.py`
- [ ] Verificar que se generó `pandas_contextual_recommendations.csv`
- [ ] Verificar que hay recomendaciones (> 0)

### Paso 3: Visualización
- [ ] Ejecutar `streamlit run streamlit_app.py`
- [ ] Verificar que el navegador se abre
- [ ] Verificar que las 6 vistas están disponibles
- [ ] Verificar que los datos se cargan correctamente

---

## 🎯 Comandos Rápidos (Copy-Paste)

```bash
# Setup completo (primera vez)
pip install -r requirements.txt
python pandas_users_events_pipeline.py
python pandas_contextual_recommendation_engine.py
streamlit run streamlit_app.py

# Solo visualizar (si ya tienes datos)
streamlit run streamlit_app.py

# Actualizar datos
python pandas_users_events_pipeline.py
python pandas_contextual_recommendation_engine.py
```

---

## 📚 Archivos Clave

| Archivo | Propósito | Generado por |
|---------|-----------|--------------|
| `pandas_users_events_pipeline.py` | Recolecta datos | Manual |
| `pandas_contextual_recommendation_engine.py` | Genera recomendaciones | Manual |
| `streamlit_app.py` | Dashboard visual | Manual |
| `data/processed/pandas_users_events.csv` | Datos unificados | Paso 1 |
| `data/final/pandas_contextual_recommendations.csv` | Recomendaciones | Paso 2 |

---

## ✅ Resumen Ultra-Rápido

```bash
# 1. Recolectar
python pandas_users_events_pipeline.py

# 2. Recomendar
python pandas_contextual_recommendation_engine.py

# 3. Visualizar
streamlit run streamlit_app.py
```

**¡Eso es todo!** 🎉


