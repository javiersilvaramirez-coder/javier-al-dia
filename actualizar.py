import json
import hashlib
import re
import html
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo
from pathlib import Path

ahora = datetime.now(timezone.utc)
fecha = ahora.astimezone(
    ZoneInfo("America/Santiago")
).strftime("%Y-%m-%d")

secciones = {
    "Atacama": [
        "Vallenar Atacama",
        "Copiapo Atacama",
        "Region de Atacama"
    ],
    "Chile": [
        "Chile politica",
        "Chile seguridad",
        "Chile salud"
    ],
    "Economía": [
        "Chile dolar cobre IPC",
        "Chile empleo inversiones"
    ],
    "Minería": [
        "Mineria Chile Atacama",
        "Licitaciones mineras Chile"
    ],
    "Fiscalización": [
        "Contraloria Chile",
        "Recursos publicos Chile"
    ],
    "Mundo": [
        "Noticias internacionales"
    ],
    "Tecnología": [
        "Inteligencia artificial tecnologia"
    ],
    "Deportes": [
        "Deportes Chile"
    ]
}

articulos = []
vistos = set()

for categoria, consultas in secciones.items():
    for consulta in consultas:
        try:
            parametros = urllib.parse.urlencode({
                "q": consulta + " when:1d",
                "hl": "es-419",
                "gl": "CL",
                "ceid": "CL:es-419"
            })

            url = (
                "https://news.google.com/rss/search?"
                + parametros
            )

            solicitud = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0"}
            )

            with urllib.request.urlopen(
                solicitud, timeout=30
            ) as respuesta:
                raiz = ET.fromstring(respuesta.read())

            cantidad = 0

            for item in raiz.findall("./channel/item"):
                try:
                    publicada = parsedate_to_datetime(
                        item.findtext("pubDate", "")
                    )
                    if publicada.tzinfo is None:
                        publicada = publicada.replace(
                            tzinfo=timezone.utc
                        )
                    if not (
                        ahora - timedelta(hours=24)
                        <= publicada <= ahora
                    ):
                        continue
                except (ValueError, TypeError):
                    continue

                titulo = item.findtext("title", "").strip()
                enlace = item.findtext("link", "").strip()
                fuente = item.findtext("source", "Google News")

                sufijo = " - " + fuente
                if titulo.endswith(sufijo):
                    titulo = titulo[:-len(sufijo)]

                clave = re.sub(
                    r"\W+", "", titulo.lower()
                )

                if not titulo or not enlace.startswith("https://"):
                    continue

                if clave in vistos or enlace in vistos:
                    continue

                vistos.add(clave)
                vistos.add(enlace)

                identificador = hashlib.sha256(
                    enlace.encode()
                ).hexdigest()[:20]

                articulos.append({
                    "id": identificador,
                    "category": categoria,
                    "title": html.unescape(titulo),
                    "summary": (
                        "Titular recopilado automaticamente. "
                        "Consulta la noticia original en el medio."
                    ),
                    "source": fuente,
                    "url": enlace
                })

                cantidad += 1
                if cantidad >= 4:
                    break

        except Exception as error:
            print(f"Error en {consulta}: {error}")

if not articulos:
    raise SystemExit(
        "No se encontraron noticias recientes. "
        "Se conservan las ediciones anteriores."
    )

archivo = Path("editions.json")

ediciones = json.loads(
    archivo.read_text(encoding="utf-8")
) if archivo.exists() else []

if not isinstance(ediciones, list):
    raise ValueError("Formato de ediciones incorrecto")

ediciones = [
    edicion for edicion in ediciones
    if edicion.get("date") != fecha
]

ediciones.append({
    "date": fecha,
    "articles": articulos
})

ediciones.sort(
    key=lambda edicion: edicion["date"],
    reverse=True
)

archivo.write_text(
    json.dumps(
        ediciones,
        ensure_ascii=False,
        indent=2
    ),
    encoding="utf-8"
)

print(f"Edicion: {fecha}")
print(f"Noticias recopiladas: {len(articulos)}")
print("Actualizacion completada")
