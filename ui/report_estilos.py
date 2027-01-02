"""Los estilos de la presentación, sin dependencias: Exportar los ofrece sin cargar PowerPoint ni Pillow."""
from __future__ import annotations

from core.idioma import t

ESTILOS = {"automatico": "Automático", "tecnologico": "Tecnológico", "ejecutivo": "Ejecutivo", "editorial": "Editorial"}
DESCRIPCIONES = {
    "automatico": "Cambia de un informe a otro: el de cada mes se ve distinto.",
    "tecnologico": "Fondo oscuro y luces. Para pantalla grande.",
    "ejecutivo": "Claro y sobrio. Para proyectar o imprimir.",
    "editorial": "Como una revista: títulos grandes y mucho aire.",
}
EXTENSIONES = {"completa": "Completa, con todo el análisis", "corta": "Corta, 7 u 8 láminas con lo esencial"}


def muestra(estilo: str, marca: str = "#4f46e5") -> str:
    """Tres láminas en miniatura de cada estilo (en «Automático», la portada de los tres). `marca`: el color del panel."""
    estilos = ("tecnologico", "ejecutivo", "editorial") if estilo == "automatico" else (estilo,) * 3
    return ('<div class="exp-muestra" aria-hidden="true">'
            + "".join(_lamina(e, 0 if estilo == "automatico" else i, marca) for i, e in enumerate(estilos)) + "</div>")


def _lamina(estilo: str, cual: int, marca: str) -> str:
    fondo, letra, suave, placa = {"tecnologico": ("#0b1022", "#f4f6ff", "#5f6d98", "#1b2446"), "ejecutivo": ("#ffffff", "#131826", "#b8c0ce", "#eef1f7"),
                                  "editorial": ("#faf7f1", "#131826", "#c3b9a6", "#eee7da")}[estilo]
    oscura = estilo == "ejecutivo" and cual == 0
    base = f'<rect width="160" height="90" fill="{"#131826" if oscura else fondo}"/>'
    titulo = "#ffffff" if oscura else letra

    def linea(x, y, w, h=3, c=suave):
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{min(h / 2, 1.5)}" fill="{c}"/>'
    if cual == 0:
        p = linea(12, 20, 16, 2.5, marca) + linea(12, 29, 58, 8, titulo) + linea(12, 43, 44) + linea(12, 50, 36)
        if estilo == "tecnologico":
            p += "".join(f'<circle cx="128" cy="36" r="{r}" fill="none" stroke="#f4f6ff" stroke-opacity=".28"/>' for r in (15, 27))
            p += '<circle cx="143" cy="36" r="2.6" fill="#22d3ee"/>' + "".join(linea(12 + i * 35, 64, 31, 16, placa) for i in range(4))
        else:
            p += f'<rect x="104" width="56" height="90" fill="{marca}"/>'
            p += "".join(linea(112, 12 + i * 18, 40, 13, "#ffffff") for i in range(4)) if estilo == "ejecutivo" else (
                linea(112, 20, 36, 10, "#ffffff") + "".join(linea(112, 46 + i * 12, 34, 1.5, "#ffffff") for i in range(3)))
    elif cual == 1:
        lado = {"tecnologico": "#242f66", "ejecutivo": marca, "editorial": "#efe8db"}[estilo]
        claro = "#ffffff" if estilo != "editorial" else letra
        p = f'<rect width="52" height="90" fill="{lado}"/>' + linea(8, 16, 34, 5, claro) + linea(8, 25, 26, 5, claro) + linea(8, 66, 30, 9, claro)
        p += "".join(f'<rect x="{62 + i * 15}" y="{62 - a}" width="10" height="{a}" rx="2" fill="{marca}" opacity="{1 if i == 5 else .5}"/>'
                     for i, a in enumerate((26, 38, 30, 34, 42, 46)))
        p += "".join(linea(62 + i * 31, 70, 27, 12, placa) for i in range(3))
    else:
        p = linea(12, 10, 80, 5, letra) + linea(12, 19, 50, 2.5)
        p += f'<path d="M20 64a24 24 0 0 1 48 0" fill="none" stroke="{placa}" stroke-width="9"/><path d="M20 64a24 24 0 0 1 30-23.2" fill="none" stroke="{marca}" stroke-width="9"/>'
        p += "".join(linea(84, 34 + i * 16, 62, 4, letra) + linea(84, 41 + i * 16, 48, 2.5) for i in range(3))
    return f'<svg viewBox="0 0 160 90">{base}{p}</svg>'


def opciones(textos: dict) -> dict:
    return {clave: t(texto) for clave, texto in textos.items()}
