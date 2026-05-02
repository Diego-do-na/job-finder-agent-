# JobAgent — Cloud Security Job Finder

Aplicación web que combina búsqueda de empleos vía API y scraping multi-fuente con análisis y ranking por IA. Diseñada para un perfil específico: estudiante de ingeniería en Guadalajara buscando internships y trabajos part-time en cloud security y DevOps.

---

## Stack

| Capa | Tecnología |
|------|-----------|
| Backend | Python 3.13 · Flask 3.x |
| IA | Google Gemini 2.5 Flash (`google-generativeai`) |
| API de empleos | Adzuna Jobs API |
| Scraping | Playwright (Chromium headless, async) |
| Frontend | HTML5 · CSS3 · Vanilla JS (sin frameworks) |

---

## Estructura del proyecto

```
Job Finder/
├── app.py               # Servidor Flask, lógica principal
├── scraper.py           # Scrapers async para LinkedIn, Indeed y OCC
├── requirements.txt     # Dependencias pip
├── .env                 # Credenciales (no versionado)
├── templates/
│   └── index.html       # SPA con dark mode estilo Linear/Vercel
└── venv/                # Entorno virtual (no versionado)
```

---

## Instalación

```bash
# 1. Crear y activar entorno virtual
python -m venv venv
source venv/bin/activate

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Instalar binario de Chromium para Playwright
playwright install chromium

# 4. Crear archivo .env con las credenciales
```

### Variables de entorno (`.env`)

```
ADZUNA_APP_ID=tu_app_id
ADZUNA_APP_KEY=tu_app_key
GEMINI_API_KEY=tu_gemini_key
```

- **Adzuna**: credenciales en [developer.adzuna.com](https://developer.adzuna.com)
- **Gemini**: API key en [Google AI Studio](https://aistudio.google.com)

---

## Ejecutar la app

```bash
python app.py
# Servidor en http://localhost:5000
```

---

## Arquitectura

### Flujo de una búsqueda

```
Usuario escribe keywords + país
        ↓
POST /buscar
        ↓
buscar_todas_fuentes(keywords, pais)
    ├── Adzuna API        → hasta 10 resultados (todos los países)
    ├── scrape_linkedin() → hasta 10 resultados (solo pais=mx)
    ├── scrape_indeed()   → hasta 10 resultados (solo pais=mx)
    └── scrape_occ()      → hasta 10 resultados (solo pais=mx)
        ↓
analizar_con_gemini(todas_las_ofertas)
    └── Gemini rankea top 5 contra el perfil del agente
        ↓
JSON { analisis, total_encontradas, por_fuente }
        ↓
Frontend parsea respuesta y renderiza cards
```

El scraping solo se activa cuando `pais == "mx"`. Si Playwright no está instalado, `SCRAPING_ENABLED = False` y la app funciona solo con Adzuna sin errores.

### Formato unificado de ofertas

Todas las fuentes (Adzuna + scrapers) normalizan al mismo dict antes de enviarse a Gemini:

```python
{
    "title":       str,
    "company":     str,
    "location":    str,
    "description": str,   # máx. 300 chars
    "url":         str,
    "salary":      str,   # "No especificado" si no hay dato
    "source":      str    # "Adzuna" | "LinkedIn" | "Indeed" | "OCC"
}
```

---

## Perfil del agente

El perfil está definido como constante `PERFIL` en `app.py` y se inyecta en cada prompt a Gemini:

- **Objetivo**: Cloud Security Engineer
- **Stack relevante**: AWS, OCI, Python, Linux, redes
- **Empresas objetivo en GDL**: Oracle, HP Enterprise, Intel, Amazon, IBM, Grid Dynamics, Luxoft, Wizeline, Clip, Konfío, Deloitte Tech, Accenture Tech, KPMG Tech
- **Penalización automática** (máx. 3/10): call centers, outsourcing genérico, puestos de ventas, empresas sin stack tecnológico

Gemini devuelve los 5 mejores resultados en formato delimitado por `---` con los campos: `RANK`, `TÍTULO`, `EMPRESA`, `UBICACIÓN`, `SALARIO`, `POR QUÉ ENCAJA`, `EMPRESA CONOCIDA`, `PUNTUACIÓN`, `URL`.

---

## API endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/` | Sirve el frontend (`index.html`) |
| `POST` | `/buscar` | Ejecuta búsqueda completa y análisis IA |
| `GET` | `/busquedas-rapidas` | Devuelve las 5 búsquedas predefinidas |

### `POST /buscar`

**Request:**
```json
{ "keywords": "cloud security intern", "pais": "mx" }
```

**Response:**
```json
{
  "analisis": "---\nRANK: 1\nTÍTULO: ...",
  "total_encontradas": 32,
  "por_fuente": { "Adzuna": 10, "LinkedIn": 8, "Indeed": 7, "OCC": 7 }
}
```

---

## Búsquedas rápidas predefinidas

Cargadas desde `/busquedas-rapidas` al abrir la app. Un clic rellena el input y ejecuta la búsqueda automáticamente.

| Label | Keywords | País |
|-------|----------|------|
| ☁️ Cloud GDL | `cloud engineer intern guadalajara` | mx |
| 🔒 Security GDL | `cybersecurity intern guadalajara` | mx |
| ⚙️ DevOps GDL | `devops intern guadalajara` | mx |
| 🌎 Cloud Remote | `cloud security engineer remote` | us |
| 🇩🇪 Cloud Europa | `cloud security intern` | gb |

---

## Scrapers (`scraper.py`)

Todas las funciones son `async` con Playwright en modo headless. Configuración común:

- **User agent**: `Chrome/120 macOS` (realista)
- **Delays**: `random.uniform(1.5, 3.5)` segundos entre acciones
- **Máximo**: 10 resultados por fuente
- **Fallo silencioso**: cualquier error retorna `[]`

| Función | URL base | Detecta bloqueo |
|---------|----------|-----------------|
| `scrape_linkedin()` | `linkedin.com/jobs/search` | Sí — authwall + login redirect |
| `scrape_indeed()` | `mx.indeed.com/jobs` | Timeout en selector principal |
| `scrape_occ()` | `occ.com.mx/empleos/de-{kw}/en-{loc}/` | Timeout en selector |

---

## Interfaz

Dark mode con estética Linear/Vercel. Todo el CSS está inline en `index.html`.

- **Dot-grid background** — textura sutil con `radial-gradient`
- **Búsquedas rápidas** — pills con animación `fadeUp` escalonada
- **Placeholder rotante** — cambia cada 2.6 s cuando el input no está enfocado
- **Skeleton loader** — 3 cards con shimmer que replica el layout real
- **Cards de resultado**:
  - Número fantasma semitransparente en el fondo (JetBrains Mono)
  - Badge `#rank` en indigo · `⭐ TOP PICK` en verde (score ≥ 8) · `✓ Empresa conocida` en azul
  - Barra de progreso animada coloreada por score (verde/amarillo/rojo)
  - Hover: `border-left` en indigo + `translateY(-1px)`
- **Contador**: `32 ofertas analizadas · Adzuna (10) · LinkedIn (8) · Indeed (7) · OCC (7) · Top 5 para tu perfil`
- **Estado vacío** — mensaje si Gemini no retorna resultados parseables
