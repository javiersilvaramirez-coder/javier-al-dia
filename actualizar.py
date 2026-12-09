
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
hoy = ahora.astimezone(ZoneInfo("America/Santiago"))
fecha = hoy.strftime("%Y-%m-%d")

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
    "Mundo": ["Noticias internacionales"],
    "Tecnología": ["Inteligencia artificial tecnologia"],
    "Deportes": ["Deportes Chile"],
    "Música": [
        "Jazz soul bossa nova musica",
        "Musica clasica conciertos",
        "Artistas musica años 80"
    ]
}

archivo = Path("editions.json")

ediciones = json.loads(
    archivo.read_text(encoding="utf-8")
) if archivo.exists() else []

if not isinstance(ediciones, list):
    raise ValueError("Formato incorrecto")

anterior = next(
    (e for e in ediciones if e.get("date") == fecha),
    {"articles": []}
)

articulos = list(anterior["articles"])

def normalizar(texto):
    return re.sub(r"\W+", "", texto.lower())

vistos = {
    normalizar(a["title"]) for a in articulos
}

enlaces = {
    a["url"] for a in articulos
}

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
                solicitud, timeout=20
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

                titulo = html.unescape(
                    item.findtext("title", "").strip()
                )

                enlace = item.findtext("link", "").strip()
                fuente = item.findtext("source", "Google News")

                sufijo = " - " + fuente

                if titulo.endswith(sufijo):
                    titulo = titulo[:-len(sufijo)]

                clave = normalizar(titulo)

                if not titulo or not enlace.startswith("https://"):
                    continue

                if clave in vistos or enlace in enlaces:
                    continue

                identificador = hashlib.sha256(
                    enlace.encode()
                ).hexdigest()[:20]

                articulos.append({
                    "id": identificador,
                    "category": categoria,
                    "title": titulo,
                    "summary": (
                        "Noticia reciente de " + fuente +
                        ". Consulta la publicación para conocer "
                        "los detalles completos."
                    ),
                    "source": fuente,
                    "url": enlace
                })

                vistos.add(clave)
                enlaces.add(enlace)

                cantidad += 1

                if cantidad >= 3:
                    break

        except Exception as error:
            print(f"Error en {consulta}: {error}")

# Seleccion musical diaria

musica = [
    ("Rod Stewart", "As Time Goes By",
     "Una interpretación romántica de un clásico."),
    ("Norah Jones", "Come Away With Me",
     "Una mezcla de jazz y suavidad para comenzar el día."),
    ("Frank Sinatra", "Fly Me to the Moon",
     "Un clásico del repertorio vocal estadounidense."),
    ("Louis Armstrong", "What a Wonderful World",
     "Una canción para apreciar las cosas sencillas."),
    ("Ella Fitzgerald", "Dream a Little Dream of Me",
     "Una voz inolvidable de la historia del jazz."),
    ("Sade", "Smooth Operator",
     "Elegancia y soul de los años ochenta."),
    ("João Gilberto", "Chega de Saudade",
     "Una pieza fundamental de la bossa nova."),
    ("Stevie Wonder", "Isn't She Lovely",
     "Una celebración musical llena de alegría."),
    ("The Carpenters", "Close to You",
     "Una melodía romántica e inolvidable."),
    ("Billy Joel", "Just the Way You Are",
     "Una canción dedicada al amor y la aceptación."),
    ("Claude Debussy", "Clair de Lune",
     "Una pausa de tranquilidad con música clásica."),
    ("Marvin Gaye", "What's Going On",
     "Un clásico del soul con un mensaje social."),
    ("George Michael", "Careless Whisper",
     "Una de las grandes baladas de los años ochenta."),
    ("Édith Piaf", "La Vie en rose",
     "Un clásico romántico de la canción francesa."),
    ("Nat King Cole", "Unforgettable",
     "Una interpretación elegante y atemporal."),
    ("Antonio Carlos Jobim", "Wave",
     "La serenidad y el encanto de la bossa nova."),
    ("Elton John", "Your Song",
     "Una hermosa canción para dedicar."),
    ("Ludovico Einaudi", "Nuvole Bianche",
     "Una selección instrumental para una mañana tranquila.")
]

indice = hoy.date().toordinal() % len(musica)
artista, cancion, descripcion = musica[indice]

id_musica = "musica-" + fecha

if not any(a["id"] == id_musica for a in articulos):

    busqueda = urllib.parse.urlencode({
        "search_query": artista + " " + cancion + " official"
    })

    articulos.append({
        "id": id_musica,
        "category": "Música",
        "title": artista + " — " + cancion,
        "summary": (
            "Nuestra recomendación musical del día. "
            + descripcion
        ),
        "source": "Buscar en YouTube",
        "url": "https://www.youtube.com/results?" + busqueda
    })

# Videos musicales para el reproductor

videos = {
    "Norah Jones": "lbjZPFBD6JU",
    "Sade": "4TYv2PhG89A"
}

for articulo in articulos:
    if articulo.get("id") == id_musica:
        video = videos.get(artista)

        if video:
            articulo["videoId"] = video
            articulo["url"] = (
                "https://www.youtube.com/watch?v=" + video
            )
            articulo["source"] = "YouTube"
            
# Conservar todas las ediciones anteriores

ediciones = [
    e for e in ediciones
    if e.get("date") != fecha
]

ediciones.append({
    "date": fecha,
    "articles": articulos
})

ediciones.sort(
    key=lambda e: e["date"],
    reverse=True
)

contenido = json.dumps(
    ediciones,
    ensure_ascii=False,
    indent=2
)

json.loads(contenido)

temporal = archivo.with_suffix(".tmp")
temporal.write_text(contenido, encoding="utf-8")
temporal.replace(archivo)

print(f"Edición: {fecha}")
print(f"Artículos: {len(articulos)}")
print("Actualización completada")
