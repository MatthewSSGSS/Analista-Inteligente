"""Vocabulario inglés de los archivos. Los nombres originales siguen siendo datos."""
import re


def palabras_ingles(patron):
    """Coincide con palabras completas, también en «net_amount», «NetAmount» y «netamount»."""
    patron = patron.replace(" ", r"[\s_.\-/]*")
    # Entre minúscula y mayúscula («CustomerName») también empieza una palabra.
    joroba = r"(?-i:(?<=[a-z])(?=[A-Z]))"
    return rf"(?:(?<![^\W_])|{joroba})(?:{patron})(?:(?![^\W_])|{joroba})"


PERSONA_INGLES = r"sales reps?|representatives?|salespeople|salespersons?|sellers?|agents?|employees?"
JEFE_INGLES = r"managers?|directors?"
SUPERVISOR_INGLES = r"supervisors?|team leads?|team leaders?|coordinators?"
PUNTO_INGLES = r"stores?|outlets?|branches?|points? of sale"
CLIENTE_INGLES = rf"customers?|clients?|{PUNTO_INGLES}"
CANAL_INGLES = r"channels?|payment methods?"
META_INGLES = r"targets?|goals?|quotas?|budgets?|planned|projected|expected|forecasts?"
CUMPLIMIENTO_INGLES = r"attainment|achievement|compliance|percent(?:age)?|pct|progress"
ESTADO_INGLES = r"cancelled|canceled|void(?:ed)?|refund(?:ed)?|returns?|returned"
NEGATIVA_INGLES = r"defects?|complaints?|overdue|delays?|backlogs?|refunds?|returns?"
BAJA_INGLES = rf"{ESTADO_INGLES}|cancellations?|reversals?|credit notes?"
RE_PERSONA_INGLES = palabras_ingles(f"{PERSONA_INGLES}|{JEFE_INGLES}|{SUPERVISOR_INGLES}")
RE_CLIENTE_INGLES = palabras_ingles(CLIENTE_INGLES)
RE_CANAL_INGLES = palabras_ingles(CANAL_INGLES)
RE_META_INGLES = re.compile(palabras_ingles(META_INGLES), re.I)

# Los alias exactos evitan que «sales» convierta «sales rep» en una medida o
# que «units» haga que «unit cost» se lea como cantidad. También protegen
# palabras inglesas válidas de las correcciones ortográficas al español.
ALIAS_INGLES = {
    "order date": "date", "invoice date": "date", "sale date": "date",
    "invoice no": "id", "invoice number": "id", "order id": "id", "order number": "id",
    "sales rep": "employee", "sales representative": "employee", "representative": "employee",
    "salesperson": "employee", "sales person": "employee", "seller": "employee",
    "employee name": "employee", "agent": "employee", "manager": "employee",
    "supervisor": "employee", "team lead": "employee", "team leader": "employee",
    "store": "customer", "outlet": "customer", "branch": "customer", "point of sale": "customer",
    "customer name": "customer", "client name": "customer", "client": "customer",
    "channel": "channel", "sales channel": "channel", "payment method": "category",
    "amount": "revenue", "net amount": "revenue", "gross amount": "revenue", "total amount": "revenue",
    "sales amount": "revenue", "net sales": "revenue", "gross sales": "revenue", "total sales": "revenue",
    "unit cost": "cost", "cogs": "cost", "cost of goods sold": "cost", "salary": "cost",
    "stock": "quantity", "inventory": "quantity", "stock level": "quantity", "units sold": "quantity",
    "margin": "percentage", "margin %": "percentage", "discount %": "discount",
    "county": "region", "zip code": "postal_code",
}
AMBIGUOS_INGLES = {"state", "department", "account", "account name"}

_ALIAS_PEGADOS = {nombre.replace(" ", ""): nombre for nombre in (*ALIAS_INGLES, *AMBIGUOS_INGLES) if " " in nombre}
# Iguales en español: por sí solas no dicen que un nombre pegado sea inglés.
_COMPARTIDAS = {"total", "region", "supervisor", "director", "no", "id"}
_PALABRAS_PEGADAS = _COMPARTIDAS | {p for nombre in (*ALIAS_INGLES, *AMBIGUOS_INGLES) for p in nombre.split()} | {
    "target", "goal", "quota", "budget", "forecast", "monthly", "product", "category", "brand", "city", "country",
    "code", "type", "price", "quantity", "qty", "sold", "revenue", "profit", "discount", "status", "customer",
    "client", "employee", "territory", "due", "ship", "created", "updated", "at",
}


def separar_ingles(nombre: str) -> str | None:
    """«NetAmount» → «Net Amount», «netamount» → «net amount»; None si no es un nombre inglés pegado."""
    nombre = str(nombre).strip()
    partes = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", nombre).split(" ")
    claves = [p.lower() for p in partes]
    if len(partes) > 1 and " " not in nombre and set(claves) <= _PALABRAS_PEGADAS and set(claves) - _COMPARTIDAS:
        return " ".join(partes)
    return _ALIAS_PEGADOS.get(nombre.lower())


def vocabulario_ingles(patrones):
    """Palabras tal como se escriben en encabezados, para el corrector."""
    return {
        palabra for texto in patrones
        for palabra in re.findall(r"[a-z]+", texto)
    }
