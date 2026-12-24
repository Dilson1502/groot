"""Catálogo de fuentes. Añadir una fuente es añadir una clase y listarla abajo."""

import json
import pathlib
import re
from collections.abc import Iterable, Sequence

from rendimiento import config
from rendimiento.descarga import descargador
from rendimiento.descarga import tipos

_SOCRATA = "https://www.datos.gov.co/resource/{}.{}"
_POWER = "https://power.larc.nasa.gov/api/temporal/monthly/point"
_CHIRPS = (
    "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/latam/tifs/"
    "chirps-v3.0.{anio}.{mes:02d}.tif"
)
_ONI = "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt"
_ALTITUD = "https://api.opentopodata.org/v1/srtm90m"
_FNC = "https://federaciondecafeteros.org/wp/estadisticas-cafeteras/"
_BANCO_MUNDIAL = "https://www.worldbank.org/en/research/commodity-markets"
_LIMITES = (
    "https://www.geoboundaries.org/data/snapshots/"
    "1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/"
    "gbOpen/COL/ADM2/geoBoundaries-COL-ADM2_simplified.geojson"
)
VARIABLES_POWER = (
    "PRECTOTCORR", "T2M", "T2M_MAX", "T2M_MIN", "RH2M", "ALLSKY_SFC_SW_DWN", "GWETROOT",
)


def leer_divipola(crudos: pathlib.Path) -> list[dict]:
    """Municipios con código de 5 dígitos y coordenadas numéricas."""
    filas = json.loads((crudos / "divipola.json").read_text(encoding="utf-8"))
    return [
        {
            "cod": f["cod_mpio"].zfill(5),
            "municipio": f["nom_mpio"],
            "departamento": f["dpto"],
            "lat": float(f["latitud"].replace(",", ".")),
            "lon": float(f["longitud"].replace(",", ".")),
        }
        for f in filas
    ]


class DatosAbiertos:
    """Consultas a datos.gov.co, agregadas en el servidor cuando son grandes."""

    nombre = "datos.gov.co"
    hilos = 4
    pausa_s = 0.0

    _CONSULTAS = {
        "eva_2007_2018.json": ("2pnw-mmge", {"$where": "cultivo in('CAFE','CACAO')"}),
        "eva_2019_2025.json": ("uejq-wxrr", {"$where": "cultivo in('Café','Cacao')"}),
        "divipola.json": ("gdxc-w37w", {}),
        "calendario.json": (
            "6nv9-uruw", {"$where": "cultivo in('Café','Cacao') and calendario='Cosechas'"},
        ),
        "suelos.json": (
            "ch4u-f3i5",
            {
                "$select": (
                    "departamento,municipio,cultivo,ph_agua_suelo,materia_organica,"
                    "fosforo_bray_ii,aluminio_intercambiable,calcio_intercambiable,"
                    "magnesio_intercambiable,potasio_intercambiable,fecha_de_an_lisis"
                ),
                "$order": "secuencial",
            },
        ),
        "coca.json": ("acs4-3wgp", {}),
        "credito.json": (
            "jjvv-55ck",
            {
                "$select": (
                    "cod_municipio,cadena,date_extract_y(fecha_credito) as anio,"
                    "sum(valor_credito) as valor,count(*) as n"
                ),
                "$where": "cadena in('Café','Cacao')",
                "$group": "cod_municipio,cadena,anio",
            },
        ),
    }
    _APTITUD = {"aptitud_cafe.json": "kwvf-nwea", "aptitud_cacao.json": "jdjx-qer4"}

    def tareas(self) -> Iterable[tipos.Tarea]:
        for destino, (conjunto, consulta) in self._CONSULTAS.items():
            yield self._tarea(destino, conjunto, consulta)
        for destino, conjunto in self._APTITUD.items():
            yield self._tarea(destino, conjunto, {
                "$select": "cod_dane_m,aptitud,sum(area_ha) as area_ha",
                "$group": "cod_dane_m,aptitud",
            })

    @staticmethod
    def _tarea(destino: str, conjunto: str, consulta: dict[str, str]) -> tipos.Tarea:
        consulta = {"$limit": "200000", **consulta}
        return tipos.Tarea(
            destino, _SOCRATA.format(conjunto, "json"), tipos.es_json, tuple(consulta.items())
        )


class LimitesMunicipales:
    """Límites del Marco Geoestadístico del DANE (2020), publicados por geoBoundaries.

    Se usa esta copia porque el servicio del geoportal del DANE falla a menudo.
    """

    nombre = "límites municipales"
    hilos = 1
    pausa_s = 0.0

    def tareas(self) -> Iterable[tipos.Tarea]:
        yield tipos.Tarea("limites_municipios.geojson", _LIMITES, tipos.es_json)


class NasaPower:
    """Clima mensual por punto, un archivo por municipio."""

    nombre = "NASA POWER"
    hilos = 5
    pausa_s = 0.0

    def __init__(self, crudos: pathlib.Path):
        self._crudos = crudos

    def tareas(self) -> Iterable[tipos.Tarea]:
        for m in leer_divipola(self._crudos):
            parametros = {
                "parameters": ",".join(VARIABLES_POWER), "community": "AG", "format": "JSON",
                "longitude": str(m["lon"]), "latitude": str(m["lat"]),
                "start": str(config.ANIO_INICIAL_CLIMA), "end": str(config.ANIO_FINAL),
            }
            yield tipos.Tarea(
                f"power/{m['cod']}.json", _POWER, tipos.es_json, tuple(parametros.items())
            )


class Chirps:
    """Lluvia mensual en cuadrícula de unos 5 km."""

    nombre = "CHIRPS v3"
    hilos = 5
    pausa_s = 0.0

    def tareas(self) -> Iterable[tipos.Tarea]:
        for anio in range(config.ANIO_INICIAL_CLIMA, config.ANIO_FINAL + 1):
            for mes in range(1, 13):
                yield tipos.Tarea(
                    f"chirps/{anio}{mes:02d}.tif", _CHIRPS.format(anio=anio, mes=mes),
                    tipos.es_tiff,
                )


class Altitud:
    """Altitud SRTM: 100 puntos por petición y una petición por segundo."""

    nombre = "altitud SRTM"
    hilos = 1
    pausa_s = 1.2
    _LOTE = 100

    def __init__(self, crudos: pathlib.Path):
        self._crudos = crudos

    def tareas(self) -> Iterable[tipos.Tarea]:
        municipios = leer_divipola(self._crudos)
        for i in range(0, len(municipios), self._LOTE):
            puntos = "|".join(f"{m['lat']},{m['lon']}" for m in municipios[i:i + self._LOTE])
            yield tipos.Tarea(
                f"altitud/{i // self._LOTE:02d}.json", _ALTITUD, tipos.es_json,
                (("locations", puntos),),
            )


class ArchivosSueltos:
    """ONI y los dos Excel cuya dirección cambia con cada edición."""

    nombre = "ONI, Federación y Banco Mundial"
    hilos = 3
    pausa_s = 0.0

    def __init__(self, cliente: descargador.ClienteHttp):
        self._cliente = cliente

    def tareas(self) -> Iterable[tipos.Tarea]:
        yield tipos.Tarea("oni.txt", _ONI, tipos.es_texto)
        yield tipos.Tarea("fnc.xlsx", self._url_fnc, tipos.es_excel)
        yield tipos.Tarea("precios_banco_mundial.xlsx", self._url_banco, tipos.es_excel)

    def _url_fnc(self) -> str:
        return self._buscar(_FNC, r'https?://[^"\s]+/Precios-area-y-produccion[^"\s]*\.xlsx')

    def _url_banco(self) -> str:
        return self._buscar(_BANCO_MUNDIAL, r'https?://[^"\s]+CMO-Historical-Data-Monthly\.xlsx')

    def _buscar(self, pagina: str, patron: str) -> str:
        texto = self._cliente.obtener(pagina).decode("utf-8", "replace")
        hallado = re.search(patron, texto, re.IGNORECASE)
        if not hallado:
            raise descargador.ErrorDescarga(f"{pagina}: no se encontró el enlace esperado")
        return hallado.group(0)


def catalogo(
    crudos: pathlib.Path, cliente: descargador.ClienteHttp
) -> Sequence[tipos.Fuente]:
    """Fuentes en orden: DIVIPOLA va primero porque POWER y altitud la necesitan."""
    return (
        DatosAbiertos(), ArchivosSueltos(cliente), LimitesMunicipales(), Altitud(crudos),
        NasaPower(crudos), Chirps(),
    )
