"""Pasa de los crudos a los datos que usan los experimentos y la app."""

import dataclasses
import logging

import pandas as pd

from rendimiento import auditoria
from rendimiento import config
from rendimiento.datos import clima
from rendimiento.datos import contexto as mod_contexto
from rendimiento.datos import eva
from rendimiento.datos import fnc
from rendimiento.datos import municipios as mod_municipios
from rendimiento.datos import variables
from rendimiento.experimentos import base


_LOG = logging.getLogger(__name__)


@dataclasses.dataclass(frozen=True)
class Preparado:
    """Contexto de los experimentos, tablas de auditoría y cubos de clima."""

    contexto: base.Contexto
    auditoria: dict[str, pd.DataFrame]
    power: clima.CuboMensual
    chirps: clima.CuboMensual | None


def preparar(rutas: config.Rutas) -> Preparado:
    """Lee, limpia y audita las fuentes, y arma las tablas de modelado."""
    crudos = rutas.crudos
    sin_depurar = eva.leer(crudos)
    depurada = eva.depurar(sin_depurar)
    municipios = mod_municipios.leer(crudos)
    mensual = fnc.produccion_mensual_t(crudos)
    por_anio = auditoria.por_anio(depurada.validos)
    contraste = auditoria.contraste_federacion(sin_depurar, mensual)

    anio_final = int(depurada.validos["anio"].max())
    _LOG.info("Último año con EVA completa: %d", anio_final)
    power = clima.leer_power(crudos, anio_final)
    try:
        chirps = clima.leer_chirps(crudos, municipios, anio_final)
    except FileNotFoundError as error:
        _LOG.warning("Se sigue sin CHIRPS: %s", error)
        chirps = None
    constructor = variables.ConstructorTabla(
        crudos, municipios, power, chirps, clima.leer_oni(crudos))
    marcados = por_anio[por_anio["ajuste_uniforme"]]
    contexto = base.Contexto(
        validos=depurada.validos,
        municipios=municipios,
        tablas={c: constructor.construir(depurada.validos, c) for c in config.CULTIVOS},
        aptitud={c: mod_contexto.aptitud(crudos, c) for c in config.CULTIVOS},
        eva_nacional_t=contraste.set_index("anio")["EVA_t"],
        fnc_mensual_t=mensual,
        anios_ajuste={
            c: tuple(marcados.loc[marcados["cultivo"] == c, "anio"]) for c in config.CULTIVOS},
    )
    tablas = {
        "registros_excluidos.csv": depurada.excluidos[
            ["cultivo", "cod", "anio", "motivo", "cosechada", "produccion", "rend"]],
        "auditoria_por_anio.csv": por_anio,
        "valores_atipicos.csv": auditoria.valores_atipicos(depurada.validos),
        "serie_nacional.csv": auditoria.serie_nacional(depurada.validos),
        "eva_vs_fnc.csv": contraste,
    }
    return Preparado(contexto, tablas, power, chirps)
