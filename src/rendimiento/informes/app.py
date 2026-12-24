"""Genera los archivos JSON que consume la app estática."""

import json
import pathlib

import numpy as np
import pandas as pd

from rendimiento import auditoria
from rendimiento import config
from rendimiento import preparacion
from rendimiento.datos import clima
from rendimiento.datos import eva
from rendimiento.experimentos import aporte_clima
from rendimiento.experimentos import base
from rendimiento.experimentos import ubicacion
from rendimiento.modelos import vecinos
from rendimiento.validacion import esquemas

_RADIO_MAXIMO_KM = 30
# Enfriamiento medio con la altura: unos 6 °C por cada 1.000 m.
_GRADOS_POR_METRO = 0.006
_ANIOS_TENDENCIA = 25
_MINIMO_ANIOS_CALIDAD = 5
_ID_COLOMBIA = "170"
_DATOS_ABIERTOS = "https://www.datos.gov.co/d/"
# Nombre, prefijo del archivo descargado y dirección para el lector.
_FUENTES = (
    ("EVA 2007-2018, Ministerio de Agricultura", eva.ARCHIVO_VIEJA, _DATOS_ABIERTOS + "2pnw-mmge"),
    ("EVA desde 2019, UPRA", eva.ARCHIVO_NUEVA, _DATOS_ABIERTOS + "uejq-wxrr"),
    ("Aptitud para café, UPRA", "aptitud_cafe", _DATOS_ABIERTOS + "kwvf-nwea"),
    ("Aptitud para cacao, UPRA", "aptitud_cacao", _DATOS_ABIERTOS + "jdjx-qer4"),
    ("Municipios (DIVIPOLA), DANE", "divipola", _DATOS_ABIERTOS + "gdxc-w37w"),
    ("Temperatura, NASA POWER", "power/", "https://power.larc.nasa.gov/"),
    ("Lluvia, CHIRPS v3", "chirps/", "https://www.chc.ucsb.edu/data/chirps3"),
    ("Altitud SRTM, OpenTopoData", "altitud/", "https://www.opentopodata.org/"),
    ("Contorno del país, Natural Earth", "contorno", "https://www.naturalearthdata.com/"),
)
_PERIODOS = ("viejo", "nuevo", "todo")


def validacion_por_cultivo(tabla: pd.DataFrame) -> dict[str, dict]:
    """Decide si la app puede clasificar zonas para cada cultivo.

    La app solo ordena zonas (bajo, medio, alto), así que se exige que los vecinos,
    entrenados con la serie vieja, ordenen los municipios no vistos en la nueva: el intervalo
    de Spearman debe quedar por encima de cero. No se exige R² > 0, que mide el nivel
    exacto; `nivelRespaldado` lo informa aparte para que la app lo advierta. El cambio
    frente a la regla original está explicado en DECISIONES.md.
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
            "respaldada": bool(cerca["spearman_ic_inf"] > 0),
            "nivelRespaldado": bool(cerca["R2"] > 0),
            "municipio": _cifras(cerca), "departamento": _cifras(lejos),
        }
    return salida


def _cifras(fila: pd.Series) -> dict[str, float]:
    campos = ("R2", "R2_ic_inf", "R2_ic_sup", "spearman", "spearman_ic_inf", "spearman_ic_sup",
              "tercio_bajo", "tercio_alto", "pct_alto_acertado")
    return {c: round(float(fila[c]), 3) for c in campos}


def calidad_del_dato(historia: list[list]) -> str:
    """Etiqueta según la parte de años copiados, ajustados o descartados."""
    if len(historia) < _MINIMO_ANIOS_CALIDAD:
        return "insuficiente"
    dudosos = sum(1 for fila in historia if fila[3]) / len(historia)
    return "buena" if dudosos < 0.25 else "regular" if dudosos < 0.5 else "baja"


class ExportadorApp:
    """Escribe municipios.json y meta.json."""

    def __init__(self, rutas: config.Rutas):
        self._crudos = rutas.crudos
        self._destino = rutas.app

    def exportar(
        self, preparado: preparacion.Preparado, tablas: dict[str, pd.DataFrame]
    ) -> None:
        """Genera todos los datos de la app.

        Args:
            preparado: Datos limpios y cubos de clima.
            tablas: CSV de resultados, por nombre de archivo.
        """
        contexto = preparado.contexto
        cultivos = {c: self._cultivo(contexto, preparado, c) for c in config.CULTIVOS}
        lluvia = self._lluvia(preparado.chirps) if preparado.chirps else {}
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
        self._escribir("meta.json", self._meta(contexto, preparado, tablas))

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
            entrada["calidad"] = calidad_del_dato(entrada["historia"])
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
    def _cambio_temperatura(power: clima.CuboMensual) -> dict[str, float]:
        """Tendencia lineal de la temperatura media anual, en °C por década."""
        j = power.variables.index("T2M")
        anual = np.nanmean(power.valores[:, j].reshape(len(power.codigos), -1, 12), axis=2)
        pendiente = np.polyfit(np.arange(anual.shape[1]), anual.T, 1)[0] * 10
        return {c: round(float(p), 3) for c, p in zip(power.codigos, pendiente)}

    def _meta(
        self, contexto: base.Contexto, preparado: preparacion.Preparado,
        tablas: dict[str, pd.DataFrame],
    ) -> dict:
        nacional = preparado.auditoria["serie_nacional.csv"]
        decision = validacion_por_cultivo(tablas["ubicacion_validacion.csv"])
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
                "cortes": {
                    p: _cortes_de_tercios(contexto.municipios, relativo, cultivo, p)
                    for p in _PERIODOS},
                "aniosAjuste": list(contexto.anios_ajuste[cultivo]),
                "clima": _aporte_clima(tablas["aporte_clima.csv"], cultivo),
            }
        return {
            "cultivos": cultivos, "vecinos": vecinos.VECINOS, "radioKm": _RADIO_MAXIMO_KM,
            "gradosPorKm": _GRADOS_POR_METRO * 1000, "aniosTendencia": _ANIOS_TENDENCIA,
            "anioInicialClima": config.ANIO_INICIAL_CLIMA, "anioFinal": contexto.anio_final,
            "anioInicial": int(contexto.validos["anio"].min()),
            "ultimoAnioSerieVieja": config.ULTIMO_ANIO_SERIE_VIEJA,
            "fuentes": self._fuentes(), "contorno": self._contorno(),
        }

    def _fuentes(self) -> list[dict[str, str]]:
        """Nombre, dirección y última fecha de descarga de cada fuente."""
        registro = json.loads(
            (self._crudos / "registro_descargas.json").read_text(encoding="utf-8"))
        salida = []
        for nombre, prefijo, enlace in _FUENTES:
            fechas = [v["fecha"][:10] for k, v in registro.items() if k.startswith(prefijo)]
            if fechas:
                salida.append({"nombre": nombre, "url": enlace, "fecha": max(fechas)})
        return salida

    def _contorno(self) -> list[list[list[float]]]:
        """Anillos [lon, lat] del contorno de Colombia en Natural Earth."""
        topologia = json.loads((self._crudos / "contorno.json").read_text(encoding="utf-8"))
        paises = topologia["objects"]["countries"]["geometries"]
        colombia = next(p for p in paises if str(p.get("id")) == _ID_COLOMBIA)
        return anillos_topojson(topologia, colombia)


def anillos_topojson(topologia: dict, geometria: dict) -> list[list[list[float]]]:
    """Convierte una geometría TopoJSON en anillos de coordenadas.

    Cada arco guarda diferencias entre puntos enteros; un índice negativo (~i) indica
    que el arco i se recorre al revés.
    """
    escala = np.array(topologia["transform"]["scale"])
    origen = np.array(topologia["transform"]["translate"])

    def arco(indice: int) -> np.ndarray:
        puntos = np.cumsum(topologia["arcs"][indice if indice >= 0 else ~indice], axis=0)
        puntos = puntos * escala + origen
        return puntos if indice >= 0 else puntos[::-1]

    poligonos = geometria["arcs"]
    if geometria["type"] == "Polygon":
        poligonos = [poligonos]
    anillos = []
    for poligono in poligonos:
        for anillo in poligono:
            partes = [arco(i) for i in anillo]
            puntos = np.concatenate([partes[0], *(p[1:] for p in partes[1:])])
            anillos.append(np.round(puntos, 3).tolist())
    return anillos


def _aporte_clima(tabla: pd.DataFrame, cultivo: str) -> dict[str, float]:
    """Aporte del clima en años futuros con LightGBM, para la sección de fiabilidad."""
    fila = tabla[
        (tabla["cultivo"] == cultivo) & (tabla["esquema"] == esquemas.ANIOS_FUTUROS)
        & (tabla["subconjunto"] == base.TODO) & (tabla["sin"] == aporte_clima.LGBM_H)
    ].iloc[0]
    return {c: round(float(fila[c]), 3)
            for c in ("R2_sin", "R2_con", "delta_R2", "ic_inf", "ic_sup")}


def _cortes_de_tercios(
    municipios: pd.DataFrame, relativo: pd.DataFrame, cultivo: str, periodo: str
) -> list[float]:
    """Cortes que separan zonas de rendimiento bajo, medio y alto.

    Se calculan sobre el promedio de los vecinos de cada municipio, sin contarlo a él,
    que es la misma cuenta que hace la app para un punto cualquiera.
    """
    promedio = ubicacion.promedio_por_municipio(relativo, cultivo, periodo)
    sitios = municipios.set_index("cod").loc[promedio.index]
    km = vecinos.distancias_km(sitios["lat"], sitios["lon"], sitios["lat"], sitios["lon"])
    np.fill_diagonal(km, np.inf)
    cercanos = np.argsort(km, axis=1, kind="stable")[:, :vecinos.VECINOS]
    zona = promedio.to_numpy()[cercanos].mean(axis=1)
    return [round(float(v), 3) for v in np.quantile(zona, [1 / 3, 2 / 3])]
