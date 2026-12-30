"""Los gráficos de lectura (ui/components/graficos_svg.py): el medidor tipo velocímetro, la evolución mes a
mes (semáforo contra la meta, promedio, tendencia, año pasado) y el acumulado del mes.

PYTHONPATH=. python tests/graficos_test.py
"""
import re

import pandas as pd

from core.lectura_comun import Meses
from core.resumen_dia import _tendencia
from ui.components import graficos_svg as G


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    print("OK  ", label)


def main():
    m0 = G.medidor(0, .8, "0 %", "de 10M", tope=1)
    m1 = G.medidor(1, .8, "100 %", "de 10M", tope=1)
    check("el medidor es un SVG accesible", '<svg' in m0 and 'role="img"' in m0)
    check("la aguja en 0 apunta al extremo izquierdo", 'transform:rotate(-180.00deg)' in m0)
    check("la aguja en el tope apunta al extremo derecho", 'transform:rotate(-0.00deg)' in m1)
    overshoot = G.medidor(2, .8, "200 %", "meta", tope=1)
    check("un valor por encima del tope no saca la aguja del arco", 'transform:rotate(-0.00deg)' in overshoot)
    check("las tres zonas del semáforo", all(c in overshoot for c in ('var(--red)', 'var(--amber)', 'var(--green)')))
    check("la marca de «lo normal hoy»", 'Lo normal hoy:' in overshoot)
    check("escapa el texto", '<b>' not in G.medidor(.5, None, '<b>', 'sub'))
    check("sin pathLength", 'pathLength' not in overshoot)

    months = [
        {"mes": "ene 26", "valor": 110, "valor_txt": "110M", "parcial": False, "meta": 100, "anio_pasado": 90},
        {"mes": "feb 26", "valor": 95, "valor_txt": "95M", "parcial": False, "meta": 100, "anio_pasado": 80},
        {"mes": "mar 26", "valor": 70, "valor_txt": "70M", "parcial": False, "meta": 100},
        {"mes": "abr 26", "valor": 50, "valor_txt": "50M", "parcial": True, "meta": 100},
    ]
    svg = G.columnas_meses(months, lambda x: f'{x:.0f}M')
    check("cada mes completo con su semáforo contra la meta", all(f'rd-nodo {c}' in svg for c in ('bien', 'alerta', 'mal')))
    partial = re.search(r'class="rd-nodo parcial[^\"]*"', svg)
    check("el mes a medias no se juzga", partial is not None and not any(c in partial.group(0) for c in ('bien', 'alerta', ' mal')))
    check("la línea del promedio", 'promedio ' in svg and 'class="rd-prom"' in svg)
    check("el año pasado: su marca y su texto", 'pasado 90M' in svg and 'class="rd-anio"' in svg)
    old = G.columnas_meses([{k: v for k, v in m.items() if k != 'anio_pasado'} for m in months], lambda x: str(x))
    check("funciona con el formato viejo (sin año pasado)", 'class="rd-meses"' in old)
    check("la leyenda solo lista lo que aparece", 'año pasado' not in old and 'va a medias' in old)
    check("los textos llevan sus tildes y símbolos (sin «?»)", "mes completo" in svg and "año pasado" in svg
          and "?" not in re.sub(r"<title>.*?</title>", "", svg))

    curve = {"dias_mes": 30, "actual": [(1, 10), (2, 20)], "anterior": [(1, 8), (2, 18)],
             "meta_curva": [(1, 9), (2, 22)], "meta": 100, "proyeccion": 90}
    a, b = G.linea_acumulada(curve, lambda x: str(x)), G.linea_acumulada(curve, lambda x: str(x))
    ids = re.findall(r'<linearGradient id="([^"]+)', a + b)
    check("dos gráficos en la página no comparten el degradado", len(ids) >= 2 and len(set(ids)) == len(ids))
    check("cada línea con su nombre al final", 'mes anterior' in a and 'lo normal' in a)
    check("dice cuánto falta para la meta", 'faltan 10' in a)
    check("el eje dice «día 1» (sin «d?a»)", "día 1" in a and "d?a" not in a)
    medio = G.medidor(.5, None, "50 %", "de 10M", tope=1)
    check("el número va debajo del eje de la aguja", 'y="150"' in medio)
    verde = G.medidor(.54, .48, "54 %", "de 89M")
    check("el relleno va en un solo color: el de su estado (verde si va adelante)",
          'stroke="var(--green)" stroke-width="14"' in verde and 'stroke="var(--red)" stroke-width="14"' not in verde)
    rojo = G.medidor(.30, .48, "30 %", "de 89M")
    check("y rojo si va muy atrás", 'stroke="var(--red)" stroke-width="14"' in rojo)

    dates = pd.date_range('2025-01-01', periods=15, freq='MS')
    df = pd.DataFrame({"fecha": dates, "valor": range(1, 16)})
    meses = Meses(df, {"dates": ["fecha"]})
    cols = meses.columnas(meses.serie(df['valor']))
    check("Meses.columnas trae el año pasado", cols[-1]['anio_pasado'] is not None)
    f = pd.Series(dates)
    v = pd.Series(range(1, 16), dtype=float)
    tendencia = _tendencia(f, v, {"mes": pd.Period('2026-03', freq='M'), "parcial": False}, None)
    check("la tendencia del tablero trae el año pasado", tendencia is not None and tendencia['meses'][-1]['anio_pasado'] is not None)


if __name__ == '__main__':
    main()
