"""Dibuja assets/cordillera-dia.svg y assets/cordillera-noche.svg con las
contribuciones públicas del último año. Solo usa la biblioteca estándar.

Cada cresta son dos meses, de izquierda a derecha. Las lomas del frente son lo
más antiguo y las cumbres del fondo, lo más reciente.
"""
import json
import math
import os
import re
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
USUARIO = os.environ.get("USUARIO", "mateobtw")
ANCHO, ALTO, CRESTAS = 846, 400, 6

TEMAS = {
    "dia": {
        "cielo": "#CFE6EE", "tinta": "#12343B", "astro": "#F2B632", "nieve": "#FFFFFF",
        "crestas": ["#8DB9C4", "#69A0AA", "#48858B", "#2F6B6B", "#1F5250", "#143C3B"],
    },
    "noche": {
        "cielo": "#17264F", "tinta": "#F6EFD9", "astro": "#F6E3A1", "nieve": "#DDE6F5",
        "crestas": ["#4A64A0", "#3A5189", "#2C4072", "#20315C", "#162448", "#0D1833"],
    },
}


def descargar_niveles():
    """Niveles diarios de 0 a 4, del más antiguo al más reciente."""
    url = f"https://github.com/users/{USUARIO}/contributions"
    peticion = urllib.request.Request(url, headers={"User-Agent": "perfil-readme"})
    with urllib.request.urlopen(peticion, timeout=30) as respuesta:
        html = respuesta.read().decode()
    dias = {}
    for celda in re.findall(r"<td[^>]*data-date[^>]*>", html):
        fecha = re.search(r'data-date="([\d-]+)"', celda)
        nivel = re.search(r'data-level="(\d)"', celda)
        if fecha and nivel:
            dias[fecha[1]] = int(nivel[1])
    if len(dias) < 300:
        sys.exit(f"GitHub devolvió {len(dias)} días; se conserva el dibujo anterior.")
    return [dias[f] for f in sorted(dias)]


def perfil(niveles, indice):
    """Altura del terreno, de 0 a 1 aproximadamente, en cada punto de la cresta."""
    puntos, n = [], len(niveles)
    for x in range(0, ANCHO + 1, 6):
        dia = x / ANCHO * (n - 1)
        # Cada día con actividad levanta un pico; los días seguidos se suman.
        actividad = sum(v * math.exp(-abs(dia - i) / 1.9) for i, v in enumerate(niveles)) / 12
        # Relieve fijo, para que un mes sin actividad sea una loma y no una recta.
        fase = indice * 2.1
        relieve = 0.10 + 0.05 * math.sin(x / 95 + fase) + 0.03 * math.sin(x / 37 + fase * 3)
        roca = 0.014 * math.sin(x * 1.7 + fase * 5) + 0.012 * math.sin(x * 0.61 + fase)
        puntos.append((x, relieve + roca + actividad))
    return puntos


def dibujar(niveles, tema, titulo):
    c = TEMAS[tema]
    tramo = len(niveles) / CRESTAS
    grupos = [niveles[round(i * tramo):round((i + 1) * tramo)] for i in range(CRESTAS)]
    grupos.reverse()  # la primera que se pinta, al fondo, es la más reciente

    partes = []
    for i, grupo in enumerate(grupos):
        base = 300 + i * 19
        alto_max = 175 - i * 14
        puntos = [(x, base - alto_max * math.tanh(h * 0.85)) for x, h in perfil(grupo, i)]
        linea = " ".join(f"{x},{y:.1f}" for x, y in puntos)
        partes.append(f'<g class="c" style="animation-delay:{(CRESTAS - 1 - i) * 90}ms">')
        partes.append(f'<polygon fill="{c["crestas"][i]}" points="0,520 {linea} {ANCHO},520"/>')
        if i == 0:
            # Nieve por encima de una cota, con el borde inferior irregular.
            cota = min(y for _, y in puntos) + 30
            borde = " ".join(
                f"{x},{max(y, cota + 9 * math.sin(k * 1.3) + 6 * math.sin(k * 0.47)):.1f}"
                for k, (x, y) in reversed(list(enumerate(puntos)))
            )
            partes.append(f'<polygon fill="{c["nieve"]}" points="{linea} {borde}"/>')
        partes.append("</g>")

    if tema == "dia":
        astro = f'<circle cx="742" cy="82" r="38" fill="{c["astro"]}"/>'
    else:
        estrellas = [(420, 150, 1.6), (585, 34, 2), (560, 118, 1.5), (640, 60, 1.8),
                     (668, 140, 1.5), (806, 44, 1.8), (815, 150, 1.6), (330, 172, 1.5), (90, 178, 1.7)]
        astro = f'<path fill="{c["astro"]}" d="M754 46a38 38 0 1 0 26 58a32 32 0 0 1-26-58z"/>' + "".join(
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c["tinta"]}"/>' for x, y, r in estrellas)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ANCHO} {ALTO}" width="{ANCHO}" height="{ALTO}" role="img" aria-label="Hola, soy Mateo. Datos, IA y producto.">
<style>
.c{{animation:subir 1.1s cubic-bezier(.2,.8,.2,1) both}}
@keyframes subir{{from{{transform:translateY(110px)}}to{{transform:none}}}}
@media (prefers-reduced-motion:reduce){{.c{{animation:none}}}}
</style>
<clipPath id="m"><rect width="{ANCHO}" height="{ALTO}" rx="10"/></clipPath>
<g clip-path="url(#m)">
<rect width="{ANCHO}" height="{ALTO}" fill="{c["cielo"]}"/>
{astro}
<path fill="{c["tinta"]}" d="{titulo["nombre"]}"/>
<path fill="{c["tinta"]}" d="{titulo["linea"]}"/>
{chr(10).join(partes)}
</g>
</svg>
"""


if __name__ == "__main__":
    niveles = descargar_niveles()
    titulo = json.loads((RAIZ / "scripts" / "titulo.json").read_text())
    for tema in TEMAS:
        (RAIZ / "assets" / f"cordillera-{tema}.svg").write_text(dibujar(niveles, tema, titulo))
    print(f"Cordillera dibujada con {len(niveles)} días.")
