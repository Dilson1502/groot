"""Catálogo de fuentes. Añadir una fuente es añadir una clase y listarla abajo."""

import json
import pathlib
import re
from collections.abc import Iterable, Sequence

from rendimiento import config
from rendimiento.descarga import descargador
from rendimiento.descarga import tipos

_SOCRATA = "https://www.datos.gov.co/resource/{}.json"
_POWER = "https://power.larc.nasa.gov/api/temporal/monthly/point"
_CHIRPS = (
    "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/latam/tifs/"
    "chirps-v3.0.{anio}.{mes:02d}.tif"
)
_ONI = "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt"
_ALTITUD = "https://api.opentopodata.org/v1/srtm90m"
_FNC = "https://federaciondecafeteros.org/wp/estadisticas-cafeteras/"
_BANCO_MUNDIAL = (
    "https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/"
    "related/CMO-Historical-Data-Monthly.xlsx"
)
_CONTORNO = "https://cdn.jsdelivr.net/npm/world-atlas@2.0.2/countries-50m.json"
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


def _consulta(destino: str, conjunto: str, **clausulas: str) -> tipos.Tarea:
    parametros = {"$limit": "200000", **{f"${k}": v for k, v in clausulas.items()}}
    return tipos.Tarea(
        destino, _SOCRATA.format(conjunto), tipos.es_json, tuple(parametros.items()))


class DatosAbiertos:
    """Evaluaciones agropecuarias, municipios, calendario y aptitud (datos.gov.co)."""

    nombre = "datos.gov.co"
    esencial = True
    hilos = 4
    pausa_s = 0.0

    def tareas(self) -> Iterable[tipos.Tarea]:
        yield _consulta("eva_2007_2018.json", "2pnw-mmge", where="cultivo in('CAFE','CACAO')")
        yield _consulta("eva_2019_2025.json", "uejq-wxrr", where="cultivo in('Café','Cacao')")
        yield _consulta("divipola.json", "gdxc-w37w")
        yield _consulta(
            "calendario.json", "6nv9-uruw",
            where="cultivo in('Café','Cacao') and calendario='Cosechas'")
        for destino, conjunto in (
            ("aptitud_cafe.json", "kwvf-nwea"), ("aptitud_cacao.json", "jdjx-qer4")):
            # Se suma en el servidor: los polígonos pesan demasiado y no se usan.
            yield _consulta(
                destino, conjunto, select="cod_dane_m,aptitud,sum(area_ha) as area_ha",
                group="cod_dane_m,aptitud")


class DatosAbiertosComplementarios:
    """Suelos, coca y crédito (datos.gov.co)."""

    nombre = "suelos, coca y crédito"
    esencial = False
    hilos = 3
    pausa_s = 0.0

    def tareas(self) -> Iterable[tipos.Tarea]:
        yield _consulta(
            "suelos.json", "ch4u-f3i5",
            select="departamento,municipio,cultivo,ph_agua_suelo,materia_organica,"
                   "fosforo_bray_ii,aluminio_intercambiable,calcio_intercambiable,"
                   "magnesio_intercambiable,potasio_intercambiable,fecha_de_an_lisis",
            order="secuencial")
        yield _consulta("coca.json", "acs4-3wgp")
        yield _consulta(
            "credito.json", "jjvv-55ck",
            select="cod_municipio,cadena,date_extract_y(fecha_credito) as anio,"
                   "sum(valor_credito) as valor,count(*) as n",
            where="cadena in('Café','Cacao')", group="cod_municipio,cadena,anio")


class NasaPower:
    """Clima mensual por punto, un archivo por municipio."""

    nombre = "NASA POWER"
    esencial = True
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
    esencial = False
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
    esencial = True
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


class Federacion:
    """Excel de la Federación; su dirección cambia cada mes y se lee de su página."""

    nombre = "Federación de Cafeteros"
    esencial = True
    hilos = 1
    pausa_s = 0.0

    def __init__(self, cliente: descargador.ClienteHttp):
        self._cliente = cliente

    def tareas(self) -> Iterable[tipos.Tarea]:
        yield tipos.Tarea("fnc.xlsx", self._buscar_url, tipos.es_excel)

    def _buscar_url(self) -> str:
        pagina = self._cliente.obtener(_FNC).decode("utf-8", "replace")
        patron = r'https?://[^"\s]+/Precios-area-y-produccion[^"\s]*\.xlsx'
        hallado = re.search(patron, pagina, re.IGNORECASE)
        if not hallado:
            raise descargador.ErrorDescarga(f"{_FNC}: no se encontró el Excel")
        return hallado.group(0)


class IndicesGlobales:
    """Índice ONI y contorno de Colombia para el mapa."""

    nombre = "ONI y contorno"
    esencial = True
    hilos = 2
    pausa_s = 0.0

    def tareas(self) -> Iterable[tipos.Tarea]:
        yield tipos.Tarea("oni.txt", _ONI, tipos.es_texto)
        yield tipos.Tarea("contorno.json", _CONTORNO, tipos.es_json)


class PreciosInternacionales:
    """Pink Sheet mensual del Banco Mundial."""

    nombre = "precios del Banco Mundial"
    esencial = False
    hilos = 1
    pausa_s = 0.0

    def tareas(self) -> Iterable[tipos.Tarea]:
        yield tipos.Tarea("precios_banco_mundial.xlsx", _BANCO_MUNDIAL, tipos.es_excel)


def catalogo(
    crudos: pathlib.Path, cliente: descargador.ClienteHttp
) -> Sequence[tipos.Fuente]:
    """Fuentes en orden: DIVIPOLA va primero porque POWER y altitud la necesitan."""
    return (
        DatosAbiertos(), DatosAbiertosComplementarios(), Federacion(cliente), IndicesGlobales(),
        PreciosInternacionales(), Altitud(crudos), NasaPower(crudos), Chirps(),
    )
