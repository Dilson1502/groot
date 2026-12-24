"""Genera los archivos JSON que consume la app estática."""

import json
import pathlib

import numpy as np
import pandas as pd
import shapely
from shapely import geometry

from rendimiento import auditoria
from rendimiento import config
from rendimiento import preparacion
from rendimiento.datos import clima
from rendimiento.datos import municipios as mod_municipios
from rendimiento.experimentos import base
from rendimiento.experimentos import ubicacion
from rendimiento.modelos import vecinos

_TOLERANCIA_MAPA_GRADOS = 0.008
_DECIMALES_MAPA = 3
_RADIO_MAXIMO_KM = 30
# Enfriamiento medio con la altura en los Andes: unos 5,5 °C por cada 1.000 m.
_GRADOS_POR_METRO = 0.0055
_PERIODOS = ("viejo", "nuevo")


def validacion_por_cultivo(tabla: pd.DataFrame) -> dict[str, dict]:
    """Decide si la app puede mostrar una estimación de zona para cada cultivo.

    La regla se fijó antes de ver los resultados: los vecinos más cercanos, entrenados
    con 2007-2018, deben ordenar los municipios no vistos en 2019-2025 (intervalo de
    Spearman por encima de cero) y acertar más que el promedio nacional (R² > 0).
    """
    prueba = tabla[
        (tabla["entrena"] == "viejo") & (tabla["evalua"] == "nuevo")
        & (tabla["modelo"] == ubicacion.VECINOS)
    ].set_index(["cultivo", "esquema"])
    salida = {}
    for cultivo in config.CULTIVOS:
        cerca = prueba.loc[(cultivo, ubicacion.MUNICIPIO_NO_VISTO)]
        lejos = prueba.loc[(cultivo, ubicacion.DEPARTAMENTO_NO_VISTO)]
        salida[cultivo] = {
            "respaldada": bool(cerca["spearman_ic_inf"] > 0 and cerca["R2"] > 0),
            "municipio": _cifras(cerca), "departamento": _cifras(lejos),
        }
    return salida


def _cifras(fila: pd.Series) -> dict[str, float]:
    campos = ("R2", "R2_ic_inf", "R2_ic_sup", "spearman", "spearman_ic_inf", "spearman_ic_sup",
              "tercio_bajo", "tercio_alto")
    return {c: round(float(fila[c]), 3) for c in campos}


class ExportadorApp:
    """Escribe municipios.json, mapa.json y resumen.json."""

    def __init__(self, rutas: config.Rutas):
        self._crudos = rutas.crudos
        self._destino = rutas.app_datos

    def exportar(self, preparado: preparacion.Preparado, validacion: pd.DataFrame) -> None:
        """Genera todos los datos de la app.

        Args:
            preparado: Datos limpios y cubos de clima.
            validacion: Tabla de `ubicacion_validacion.csv`.
        """
        contexto = preparado.contexto
        cultivos = {c: self._cultivo(contexto, preparado, c) for c in config.CULTIVOS}
        lluvia = self._lluvia(preparado.chirps)
        cambio = self._cambio_temperatura(preparado.power)
        municipios = []
        for m in contexto.municipios.sort_values("cod").itertuples():
            municipios.append({
                "cod": m.cod, "nombre": m.municipio, "dep": m.departamento,
                "lat": round(m.lat, 4), "lon": round(m.lon, 4),
                "alt": None if np.isnan(m.altitud) else round(m.altitud),
                "lluvia": lluvia.get(m.cod), "cambioTemp": cambio.get(m.cod),
                "cultivos": {
                    c: datos[m.cod] for c, datos in cultivos.items() if m.cod in datos},
            })
        self._escribir("municipios.json", municipios)
        self._escribir("mapa.json", self._mapa(contexto.municipios))
        self._escribir("resumen.json", self._resumen(contexto, preparado, validacion))

    def _escribir(self, nombre: str, contenido) -> None:
        texto = json.dumps(contenido, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        (self._destino / nombre).write_text(texto, encoding="utf-8", newline="\n")

    def _cultivo(
        self, contexto: base.Contexto, preparado: preparacion.Preparado, cultivo: str
    ) -> dict[str, dict]:
        validos = contexto.validos[contexto.validos["cultivo"] == cultivo]
        historia = self._historia(
            validos, preparado.auditoria["registros_excluidos.csv"].query("cultivo == @cultivo"),
            contexto.anios_ajuste[cultivo])
        relativo = ubicacion.rendimiento_relativo(contexto.validos)
        promedios = {
            p: ubicacion.promedio_por_municipio(relativo, cultivo, p) for p in _PERIODOS}
        aptitud = contexto.aptitud[cultivo].round(1)
        salida = {}
        for cod in sorted(set(historia) | set(aptitud.index)):
            entrada = {"historia": historia.get(cod, [])}
            entrada["relativo"] = {
                p: round(float(serie[cod]), 3) for p, serie in promedios.items()
                if cod in serie.index}
            if cod in aptitud.index:
                entrada["aptitud"] = {
                    c.removeprefix("aptitud_"): float(v) for c, v in aptitud.loc[cod].items()}
            salida[cod] = entrada
        return salida

    @staticmethod
    def _historia(
        validos: pd.DataFrame, excluidos: pd.DataFrame, anios_ajuste: tuple[int, ...]
    ) -> dict[str, list]:
        """Por municipio, filas [año, rendimiento o nulo, área, marca]."""
        cambios = auditoria.cambios_anuales(validos).set_index(["cod", "anio"])
        copiados = set(cambios.index[cambios["repite_rend"]])
        ajustados = {
            clave for clave in cambios.index[cambios["mismo_factor"]] if clave[1] in anios_ajuste}
        historia = {}
        for f in validos.itertuples():
            clave = (f.cod, f.anio)
            marca = "copiado" if clave in copiados else "ajustado" if clave in ajustados else ""
            historia.setdefault(f.cod, []).append(
                [f.anio, round(f.rend, 3), round(f.cosechada), marca])
        for f in excluidos.itertuples():
            historia.setdefault(f.cod, []).append([f.anio, None, None, f.motivo])
        return {cod: sorted(filas, key=lambda fila: fila[0]) for cod, filas in historia.items()}

    @staticmethod
    def _lluvia(chirps: clima.CuboMensual) -> dict[str, list[int]]:
        """Lluvia media de cada mes en mm, de toda la serie disponible."""
        por_mes = np.nanmean(
            chirps.valores.reshape(len(chirps.codigos), -1, 12), axis=1)
        return {
            c: [round(v) for v in fila]
            for c, fila in zip(chirps.codigos, por_mes) if np.isfinite(fila).all()}

    @staticmethod
    def _cambio_temperatura(power: clima.CuboMensual) -> dict[str, list[float]]:
        """Tendencia lineal: [°C por década, metros de altitud equivalentes por década]."""
        j = power.variables.index("T2M")
        anual = np.nanmean(power.valores[:, j].reshape(len(power.codigos), -1, 12), axis=2)
        pendiente = np.polyfit(np.arange(anual.shape[1]), anual.T, 1)[0] * 10
        return {
            c: [round(float(p), 2), round(float(p) / _GRADOS_POR_METRO)]
            for c, p in zip(power.codigos, pendiente)}

    def _mapa(self, municipios: pd.DataFrame) -> dict[str, list]:
        """Polígonos simplificados sin huecos entre vecinos: cod → anillos [lon, lat]."""
        texto = (self._crudos / "limites_municipios.geojson").read_text(encoding="utf-8")
        elementos = json.loads(texto)["features"]
        formas = np.array(
            [shapely.make_valid(geometry.shape(e["geometry"])) for e in elementos])
        nombres = [e["properties"]["shapeName"] for e in elementos]
        codigos = _codigos_de_poligonos(formas, nombres, municipios)
        simples = shapely.coverage_simplify(formas, _TOLERANCIA_MAPA_GRADOS)
        salida = {}
        for cod, forma in sorted(zip(codigos, simples), key=lambda par: par[0]):
            anillos = []
            for parte in shapely.get_parts(shapely.get_parts(forma)):
                if parte.geom_type == "Polygon":
                    for anillo in (parte.exterior, *parte.interiors):
                        anillos.append(np.round(anillo.coords, _DECIMALES_MAPA)[:, :2].tolist())
            salida[cod] = anillos
        return salida

    @staticmethod
    def _resumen(
        contexto: base.Contexto, preparado: preparacion.Preparado, validacion: pd.DataFrame
    ) -> dict:
        nacional = preparado.auditoria["serie_nacional.csv"]
        decision = validacion_por_cultivo(validacion)
        relativo = ubicacion.rendimiento_relativo(contexto.validos)
        cultivos = {}
        for cultivo in config.CULTIVOS:
            serie = nacional[nacional["cultivo"] == cultivo]
            medias = {}
            for periodo in _PERIODOS:
                desde, hasta = ubicacion.PERIODOS[periodo]
                medias[periodo] = round(
                    float(serie[serie["anio"].between(desde, hasta)]["rend_nacional"].mean()), 3)
            cultivos[cultivo] = {
                **decision[cultivo], "nacional": medias,
                "cortes": _cortes_de_tercios(contexto.municipios, relativo, cultivo),
                "aniosAjuste": list(contexto.anios_ajuste[cultivo]),
            }
        return {"cultivos": cultivos, "vecinos": vecinos.VECINOS, "radioKm": _RADIO_MAXIMO_KM}


def _cortes_de_tercios(
    municipios: pd.DataFrame, relativo: pd.DataFrame, cultivo: str
) -> list[float]:
    """Cortes que separan zonas de rendimiento bajo, medio y alto.

    Se calculan sobre el promedio de los vecinos de cada municipio, sin contarlo a él,
    que es la misma cuenta que hace la app para un punto cualquiera.
    """
    promedio = ubicacion.promedio_por_municipio(relativo, cultivo, "todo")
    sitios = municipios.set_index("cod").loc[promedio.index]
    km = vecinos.distancias_km(sitios["lat"], sitios["lon"], sitios["lat"], sitios["lon"])
    np.fill_diagonal(km, np.inf)
    cercanos = np.argsort(km, axis=1, kind="stable")[:, :vecinos.VECINOS]
    zona = promedio.to_numpy()[cercanos].mean(axis=1)
    return [round(float(v), 3) for v in np.quantile(zona, [1 / 3, 2 / 3])]


def _codigos_de_poligonos(
    formas: np.ndarray, nombres: list[str], municipios: pd.DataFrame
) -> list[str]:
    """Asigna a cada polígono el código de la cabecera que contiene.

    Si la cabecera cae fuera de su polígono por la simplificación, se busca entre los
    códigos libres el del mismo nombre más cercano.
    """
    puntos = shapely.points(municipios["lon"], municipios["lat"])
    dentro_forma, dentro_punto = shapely.STRtree(puntos).query(formas, predicate="contains")
    asignados: dict[int, str] = {}
    libres = municipios.assign(clave=municipios["municipio"].map(mod_municipios.normalizar_nombre))
    for i in range(len(formas)):
        clave = mod_municipios.normalizar_nombre(nombres[i])
        candidatos = libres.iloc[dentro_punto[dentro_forma == i]]
        mismos = candidatos[candidatos["clave"] == clave]
        elegido = mismos if len(mismos) else candidatos
        if len(elegido):
            asignados[i] = elegido["cod"].iloc[0]
    for i in range(len(formas)):
        if i in asignados:
            continue
        clave = mod_municipios.normalizar_nombre(nombres[i])
        restantes = libres[~libres["cod"].isin(asignados.values())]
        candidatos = restantes[restantes["clave"] == clave]
        candidatos = candidatos if len(candidatos) else restantes
        distancia = shapely.distance(formas[i], shapely.points(candidatos["lon"], candidatos["lat"]))
        asignados[i] = candidatos["cod"].iloc[int(np.argmin(distancia))]
    return [asignados[i] for i in range(len(formas))]
