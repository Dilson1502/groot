"""Estadísticas de la Federación Nacional de Cafeteros y precios internacionales."""

import datetime
import pathlib
import re

import openpyxl
import pandas as pd

KG_POR_SACO = 60


def _hoja(ruta: pathlib.Path, patron: str) -> list[tuple]:
    """Filas de la primera hoja cuyo nombre contiene el patrón."""
    libro = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    for hoja in libro:
        if re.search(patron, hoja.title, re.IGNORECASE):
            return list(hoja.iter_rows(values_only=True))
    raise ValueError(f"{ruta.name}: no hay una hoja que contenga «{patron}»")


def _serie_mensual(filas: list[tuple]) -> pd.Series:
    pares = {}
    for fila in filas:
        for i, valor in enumerate(fila[:-1]):
            if isinstance(valor, datetime.datetime) and isinstance(fila[i + 1], (int, float)):
                pares[pd.Period(valor, "M")] = float(fila[i + 1])
                break
    return pd.Series(pares).sort_index()


def produccion_mensual_t(crudos: pathlib.Path) -> pd.Series:
    """Producción registrada en toneladas de café verde, por mes."""
    miles_de_sacos = _serie_mensual(_hoja(crudos / "fnc.xlsx", "Producción mensual"))
    return miles_de_sacos * KG_POR_SACO


def precio_interno_mensual(crudos: pathlib.Path) -> pd.Series:
    """Precio interno en pesos por carga de 125 kg de pergamino seco."""
    return _serie_mensual(_hoja(crudos / "fnc.xlsx", "Precio Interno Mensual"))


def tecnificacion(crudos: pathlib.Path) -> pd.DataFrame:
    """Área por departamento, año y clase de tecnificación, en miles de hectáreas."""
    filas = _hoja(crudos / "fnc.xlsx", "tecnifi")
    inicio = next(i for i, f in enumerate(filas) if f and "Departamento" in f)
    clases, anios = filas[inicio], filas[inicio + 1]
    clase, bloques = None, {}
    for j in range(len(anios)):
        if clases[j] and clases[j] != "Departamento":
            clase = re.sub(r"\s*/\d+$", "", str(clases[j])).strip()
        hallado = re.match(r"(20\d\d)", str(anios[j] or ""))
        if clase and hallado:
            bloques[j] = (clase, int(hallado.group(1)))
    columna_nombre = clases.index("Departamento")
    registros = [
        (str(fila[columna_nombre]).strip(), clase, anio, float(fila[j]))
        for fila in filas[inicio + 2:]
        if fila[columna_nombre]
        for j, (clase, anio) in bloques.items()
        if isinstance(fila[j], (int, float))
    ]
    return pd.DataFrame(registros, columns=["departamento", "clase", "anio", "miles_ha"])


def precios_internacionales(crudos: pathlib.Path) -> pd.DataFrame:
    """Precios mensuales de cacao y café arábigo en USD/kg (Pink Sheet)."""
    filas = _hoja(crudos / "precios_banco_mundial.xlsx", "Monthly Prices")
    inicio = next(i for i, f in enumerate(filas) if "Cocoa" in f)
    columnas = {"CACAO": filas[inicio].index("Cocoa"),
                "CAFE": filas[inicio].index("Coffee, Arabica")}
    registros = {}
    for fila in filas[inicio + 1:]:
        hallado = re.fullmatch(r"(\d{4})M(\d{2})", str(fila[0] or ""))
        if hallado:
            mes = pd.Period(year=int(hallado.group(1)), month=int(hallado.group(2)), freq="M")
            registros[mes] = {
                c: fila[j] if isinstance(fila[j], (int, float)) else None
                for c, j in columnas.items()
            }
    return pd.DataFrame.from_dict(registros, orient="index").astype(float)
