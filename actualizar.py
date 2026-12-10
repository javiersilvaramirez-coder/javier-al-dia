
import json
import hashlib
import re
import unicodedata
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

MAXIMO_POR_SECCION = 8

LUGARES_ATACAMA = (
    "atacama", "copiapo", "vallenar", "huasco", "caldera", "chanaral",
    "tierra amarilla", "freirina", "alto del carmen", "diego de almagro"
)

def sin_tildes(texto):
    return "".join(
        c for c in unicodedata.normalize("NFD", texto.lower())
        if unicodedata.category(c) != "Mn"
    )

def palabras(titulo):
    return {p for p in re.findall(r"[a-z0-9]+", sin_tildes(titulo)) if len(p) > 3}

def parecidos(a, b):
    comunes = len(a & b)
    return comunes >= 3 and comunes / min(len(a), len(b)) >= 0.5

def limpiar(lista):
    """Quita repetidas y ajenas a Atacama, y limita cada seccion."""
    resultado, vistas, cuenta = [], [], {}
    for a in lista:
        if str(a.get("id", "")).startswith("musica-"):
            resultado.append(a)
            continue
        categoria = a["category"]
        if categoria == "Atacama" and not any(
            lugar in sin_tildes(a["title"]) for lugar in LUGARES_ATACAMA
        ):
            continue
        claves = palabras(a["title"])
        if cuenta.get(categoria, 0) >= MAXIMO_POR_SECCION:
            continue
        if any(parecidos(claves, otras) for otras in vistas):
            continue
        vistas.append(claves)
        cuenta[categoria] = cuenta.get(categoria, 0) + 1
        resultado.append(a)
    return resultado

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
previos = len(articulos)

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
                    "summary": "",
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
    "Rod Stewart": "ihqPIpBF5U0",
    "Norah Jones": "lbjZPFBD6JU",
    "Frank Sinatra": "JYuyWrkwpok",
    "Louis Armstrong": "VqhCQZaH4Vs",
    "Ella Fitzgerald": "OAVZuSoP8dk",
    "Sade": "4TYv2PhG89A",
    "João Gilberto": "Y0a0QuLEC8A",
    "Stevie Wonder": "7YGc6RMOYF8",
    "The Carpenters": "M268Csnue9I",
    "Billy Joel": "4SNrHXOpaSQ",
    "Claude Debussy": "-Bxpm0EmOMU",
    "Marvin Gaye": "ApthDWoPMFQ",
    "George Michael": "izGwDsrQ1eQ",
    "Édith Piaf": "sDS5-gMj8hw",
    "Nat King Cole": "UvTnTXKl69Q",
    "Antonio Carlos Jobim": "JGqzKmp_5Bg",
    "Elton John": "FT3D1Cu6g10",
    "Ludovico Einaudi": "sR2W2scFS4Y"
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
            
# Ordenar lo nuevo primero y limpiar
articulos = limpiar(articulos[previos:] + articulos[:previos])

# Conservar todas las ediciones anteriores

ediciones = [
    e for e in ediciones
    if e.get("date") != fecha
]

for e in ediciones:
    e["articles"] = limpiar(e["articles"])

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
