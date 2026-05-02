from flask import Flask, render_template, jsonify, request
from dotenv import load_dotenv
from google import genai
import requests
import os
import json
import asyncio

try:
    from scraper import scrape_linkedin, scrape_indeed, scrape_occ
    SCRAPING_ENABLED = True
except ImportError:
    SCRAPING_ENABLED = False

load_dotenv()

app = Flask(__name__)

ADZUNA_APP_ID = os.getenv("ADZUNA_APP_ID")
ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=GEMINI_API_KEY)

PERFIL = os.getenv("PERFIL_USUARIO", "Estudiante de ingeniería buscando internship en tecnología.")

BUSQUEDAS_RAPIDAS = [
    {"label": "☁️ Cloud GDL", "keywords": "cloud engineer intern guadalajara", "pais": "mx"},
    {"label": "🔒 Security GDL", "keywords": "cybersecurity intern guadalajara", "pais": "mx"},
    {"label": "⚙️ DevOps GDL", "keywords": "devops intern guadalajara", "pais": "mx"},
    {"label": "🌎 Cloud Remote", "keywords": "cloud security engineer remote", "pais": "us"},
    {"label": "🇩🇪 Cloud Europa", "keywords": "cloud security intern", "pais": "gb"},
]

def buscar_todas_fuentes(keywords, pais="mx"):
    ofertas_adzuna = buscar_ofertas(keywords, pais)

    adzuna_normalizadas = []
    for o in ofertas_adzuna:
        sal_min = o.get("salary_min", "")
        sal_max = o.get("salary_max", "")
        adzuna_normalizadas.append({
            "title":       o.get("title", ""),
            "company":     o.get("company", {}).get("display_name", ""),
            "location":    o.get("location", {}).get("display_name", ""),
            "description": o.get("description", "")[:300],
            "url":         o.get("redirect_url", ""),
            "salary":      f"{sal_min} - {sal_max}" if (sal_min or sal_max) else "No especificado",
            "source":      "Adzuna"
        })

    scraped = []
    if pais == "mx" and SCRAPING_ENABLED:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            linkedin = loop.run_until_complete(scrape_linkedin(keywords))
            indeed   = loop.run_until_complete(scrape_indeed(keywords))
            occ      = loop.run_until_complete(scrape_occ(keywords))
            scraped  = linkedin + indeed + occ
        except Exception as e:
            print(f"Error en scraping: {e}")
        finally:
            loop.close()

    return adzuna_normalizadas + scraped


def buscar_ofertas(keywords, pais="mx", cantidad=10):
    url = f"https://api.adzuna.com/v1/api/jobs/{pais}/search/1"
    params = {
        "app_id": ADZUNA_APP_ID,
        "app_key": ADZUNA_APP_KEY,
        "results_per_page": cantidad,
        "what": keywords,
        "content-type": "application/json"
    }
    response = requests.get(url, params=params)
    if response.status_code == 200:
        return response.json().get("results", [])
    return []

def analizar_con_gemini(ofertas):
    if not ofertas:
        return "No se encontraron ofertas para analizar."

    ofertas_resumidas = []
    for o in ofertas:
        ofertas_resumidas.append({
            "titulo":      o.get("title", ""),
            "empresa":     o.get("company", ""),
            "ubicacion":   o.get("location", ""),
            "salario":     o.get("salary", "No especificado"),
            "descripcion": o.get("description", "")[:300],
            "url":         o.get("url", ""),
            "fuente":      o.get("source", "")
        })

    prompt = f"""
Eres un agente de búsqueda de empleo especializado. Analiza estas ofertas y rankéalas
según qué tan bien encajan con este perfil:

PERFIL:
{PERFIL}

REGLAS DE PENALIZACIÓN — máximo 3/10 para ofertas que sean:
- Call centers o soporte técnico de primer nivel
- Empresas de outsourcing genérico sin stack tecnológico relevante
- Puestos de ventas, preventa o account management
- Empresas sin presencia tecnológica relevante (cloud, seguridad, DevOps, software)

EMPRESAS CONOCIDAS (alta puntuación si hay buen fit): Oracle, HP Enterprise, Intel, Amazon, IBM,
Grid Dynamics, Luxoft, Wizeline, Clip, Konfío, Deloitte Tech, Accenture Tech, KPMG Tech,
Microsoft, Google, Cisco, Palo Alto Networks, CrowdStrike, y empresas tech similares.

OFERTAS:
{json.dumps(ofertas_resumidas, ensure_ascii=False, indent=2)}

Para cada oferta responde en este formato exacto (sin texto adicional entre bloques):
---
RANK: [número]
TÍTULO: [título del puesto]
EMPRESA: [nombre]
UBICACIÓN: [ubicación]
SALARIO: [rango o "No especificado"]
POR QUÉ ENCAJA: [2-3 oraciones explicando por qué es buena para el perfil]
EMPRESA CONOCIDA: [Sí - es empresa tech de alto nivel / No - empresa desconocida o no relevante]
PUNTUACIÓN: [1-10]
URL: [url]
---

Solo incluye las 5 mejores ofertas después de aplicar las penalizaciones. Rankea de mayor a menor puntuación.
"""

    response = client.models.generate_content(
        model="models/gemini-2.5-flash",
        contents=prompt
    )
    return response.text

@app.route("/busquedas-rapidas")
def busquedas_rapidas():
    return jsonify(BUSQUEDAS_RAPIDAS)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/buscar", methods=["POST"])
def buscar():
    data = request.json
    keywords = data.get("keywords", "cloud security engineer")
    pais = data.get("pais", "mx")

    todas = buscar_todas_fuentes(keywords, pais)
    analisis = analizar_con_gemini(todas)

    por_fuente = {}
    for o in todas:
        src = o.get("source", "Desconocido")
        por_fuente[src] = por_fuente.get(src, 0) + 1

    return jsonify({
        "analisis": analisis,
        "total_encontradas": len(todas),
        "por_fuente": por_fuente
    })

if __name__ == "__main__":
    app.run(debug=True)