"""Pregunta 2: ¿qué otros datos abiertos ayudan por encima del historial?"""

import pandas as pd

from rendimiento import config
from rendimiento.datos import variables
from rendimiento.experimentos import base
from rendimiento.modelos import aprendizaje
from rendimiento.modelos import base as modelos_base
from rendimiento.validacion import esquemas
from rendimiento.validacion import evaluador

_BLOQUES = {
    "enso": "ENSO (ONI)", "chirps": "lluvia CHIRPS", "aptitud": "aptitud UPRA",
    "suelos": "suelos Agrosavia", "coca": "coca", "credito": "crédito FINAGRO",
    "precios": "precios", "tecnificacion": "tecnificación del café",
    "climatologia": "clima medio del sitio",
}
_CREADORES = {"ridge": aprendizaje.Ridge, "lgbm": aprendizaje.Lgbm}
_SIN = "historial"


class OtrosDatos:
    """Añade cada bloque por separado al historial y mide el cambio en años futuros."""

    nombre = "otros datos abiertos"

    def ejecutar(self, contexto: base.Contexto) -> dict[str, pd.DataFrame]:
        filas = []
        for cultivo, tabla in contexto.tablas.items():
            for modelo, crear in _CREADORES.items():
                ancha = evaluador.en_columnas(evaluador.predecir(
                    tabla.filas, esquemas.AniosFuturos(), self._modelos(tabla, crear)))
                for recorte, parte in base.subconjuntos(
                        ancha, contexto.anios_ajuste[cultivo]).items():
                    filas += [
                        {"cultivo": cultivo, "subconjunto": recorte, "modelo": modelo,
                         "bloque": nombre, **base.fila_aporte(parte, _SIN, nombre)}
                        for clave, nombre in _BLOQUES.items() if clave in tabla.bloques
                    ]
        return {"otros_datos.csv": pd.DataFrame(filas)}

    @staticmethod
    def _modelos(tabla: variables.TablaModelado, crear) -> list[modelos_base.Especificacion]:
        historial = tabla.columnas("historial")
        return [modelos_base.Especificacion(_SIN, crear, historial)] + [
            modelos_base.Especificacion(nombre, crear, tabla.columnas("historial", clave))
            for clave, nombre in _BLOQUES.items() if clave in tabla.bloques
        ]


_PRIMER_ANIO_COINCIDENTE = 2013
FNC_ANUAL = "+ producción FNC anual"
_FNC_PARCIAL = "+ producción FNC enero-septiembre"
_CLIMA = "+ clima"
_FNC_Y_CLIMA = "+ producción FNC anual y clima"


def factor_nacional(
    eva_t: pd.Series, fnc_mensual_t: pd.Series, ultimo_mes: int = 12
) -> pd.Series:
    """Cambio nacional esperado de la producción EVA frente al año anterior.

    Usa solo lo que se conoce antes de publicarse la EVA del año: la producción de la
    Federación de ese año y los totales del año anterior. Antes de 2013 las dos fuentes
    no coinciden en nivel, así que para esos años (solo entrenamiento) se usa el cambio
    de la propia Federación.

    Args:
        eva_t: Total EVA por año.
        fnc_mensual_t: Producción mensual de la Federación.
        ultimo_mes: Último mes conocido del año; 12 usa el año completo.
    """
    anio, mes = fnc_mensual_t.index.year, fnc_mensual_t.index.month
    completa = fnc_mensual_t.groupby(anio).sum()
    parcial = fnc_mensual_t[mes <= ultimo_mes].groupby(anio[mes <= ultimo_mes]).sum()
    crecimiento = parcial / parcial.shift(1)
    # Con el año completo, estimada = producción registrada del año.
    estimada = completa.shift(1) * crecimiento
    factor = (estimada / eva_t.reindex(completa.index).shift(1)).where(
        completa.index > _PRIMER_ANIO_COINCIDENTE, crecimiento)
    return factor


class ProduccionNacional:
    """Corrige el rendimiento municipal con la producción nacional de café."""

    nombre = "producción de la Federación"

    def ejecutar(self, contexto: base.Contexto) -> dict[str, pd.DataFrame]:
        tabla = contexto.tablas[config.CAFE]
        filas = tabla.filas.copy()
        for sufijo, mes in (("anual", 12), ("parcial", 9)):
            factor = factor_nacional(contexto.eva_nacional_t, contexto.fnc_mensual_t, mes)
            filas[f"factor_{sufijo}"] = filas["anio"].map(factor)
            filas[f"lag1_{sufijo}"] = filas["lag1"] * filas[f"factor_{sufijo}"]
        esquema = esquemas.AniosFuturos(desde=_PRIMER_ANIO_COINCIDENTE + 1)
        salida = []
        for modelo, especificaciones in self._modelos(tabla).items():
            ancha = evaluador.en_columnas(evaluador.predecir(filas, esquema, especificaciones))
            for recorte, parte in self._recortes(
                    ancha, contexto.anios_ajuste[config.CAFE]).items():
                salida += [
                    {"subconjunto": recorte, "modelo": modelo, "bloque": e.nombre,
                     **base.fila_aporte(parte, _SIN, e.nombre)}
                    for e in especificaciones[1:]
                ]
        return {"aporte_fnc.csv": pd.DataFrame(salida)}

    @staticmethod
    def _recortes(ancha: pd.DataFrame, ajuste: tuple[int, ...]) -> dict[str, pd.DataFrame]:
        recortes = base.subconjuntos(ancha, ajuste)
        anio = ancha.index.get_level_values("anio")
        # Va al final para conservar el orden de las filas del CSV.
        todo = recortes.pop(base.TODO)
        return {**recortes, f"{base.TODO} {anio.min()}-{anio.max()}": todo}

    @staticmethod
    def _modelos(
        tabla: variables.TablaModelado,
    ) -> dict[str, list[modelos_base.Especificacion]]:
        def regla(nombre: str, columna: str) -> modelos_base.Especificacion:
            return modelos_base.Especificacion(
                nombre, lambda: modelos_base.Columna(columna), (columna,))

        historial = tabla.columnas("historial")
        clima = tabla.columnas("clima")
        anual, parcial = ("factor_anual", "lag1_anual"), ("factor_parcial", "lag1_parcial")
        modelos = {"regla": [
            regla(_SIN, "lag1"), regla(FNC_ANUAL, "lag1_anual"),
            regla(_FNC_PARCIAL, "lag1_parcial"),
        ]}
        for nombre, crear in _CREADORES.items():
            modelos[nombre] = [
                modelos_base.Especificacion(_SIN, crear, historial),
                modelos_base.Especificacion(FNC_ANUAL, crear, historial + anual),
                modelos_base.Especificacion(_FNC_PARCIAL, crear, historial + parcial),
                modelos_base.Especificacion(_CLIMA, crear, historial + clima),
                modelos_base.Especificacion(_FNC_Y_CLIMA, crear, historial + anual + clima),
            ]
        return modelos
