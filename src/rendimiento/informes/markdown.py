"""Escribe RESULTADOS.md. Todas las cifras y conclusiones salen de los CSV."""

import json
from collections.abc import Iterable

import pandas as pd

from rendimiento import config
from rendimiento.descarga import __main__ as descarga
from rendimiento.experimentos import aporte_clima
from rendimiento.experimentos import base
from rendimiento.experimentos import otros_datos
from rendimiento.experimentos import ubicacion
from rendimiento.validacion import esquemas

_NOMBRE = {config.CAFE: "café", config.CACAO: "cacao"}
_MODELOS_CLIMA = {"ridge": aporte_clima.RIDGE_HC, "LightGBM": aporte_clima.LGBM_HCE}
_MINIMO_ATIPICOS = 10


def _n(valor: float, decimales: int = 2) -> str:
    """Número con punto decimal; evita el «-0.00»."""
    texto = f"{valor:.{decimales}f}"
    return texto.lstrip("-") if float(texto) == 0 else texto


def _con_ic(fila: pd.Series, valor: str = "delta_R2", prefijo: str = "",
            decimales: int = 3) -> str:
    extremos = (_n(fila[f"{prefijo}{lado}"], decimales) for lado in ("ic_inf", "ic_sup"))
    return f"{_n(fila[valor], decimales)} (IC 95 %: {' a '.join(extremos)})"


def _con_ic_orden(fila: pd.Series) -> str:
    return _con_ic(fila, "spearman", "spearman_", decimales=2)


def _lectura(fila: pd.Series) -> str:
    """Conclusión que permite el intervalo, sin ir más allá."""
    if fila["ic_inf"] > 0:
        return "mejora"
    return "empeora" if fila["ic_sup"] < 0 else "no se distingue de cero"


def _tabla(encabezados: Iterable[str], filas: Iterable[Iterable[str]]) -> str:
    encabezados = list(encabezados)
    lineas = [encabezados, ["---"] * len(encabezados), *filas]
    return "\n".join("| " + " | ".join(map(str, fila)) + " |" for fila in lineas)


def _elegir(tabla: pd.DataFrame, **condiciones) -> pd.DataFrame:
    for columna, valor in condiciones.items():
        tabla = tabla[tabla[columna] == valor]
    return tabla


class Informe:
    """Redacta el informe a partir de las tablas de resultados."""

    def __init__(self, tablas: dict[str, pd.DataFrame], fallos: dict[str, str],
                 viejas: dict[str, str]):
        self._t = tablas
        self._fallos = fallos
        self._viejas = viejas
        anios = tablas["serie_nacional.csv"]["anio"]
        self._inicio, self._fin = int(anios.min()), int(anios.max())
        corte = config.ULTIMO_ANIO_SERIE_VIEJA
        self._viejo, self._nuevo = f"{self._inicio}-{corte}", f"{corte + 1}-{self._fin}"

    def texto(self) -> str:
        """Documento completo en Markdown."""
        secciones = (
            self._respuestas(), self._auditoria(), self._clima(), self._otros(),
            self._ubicacion(), self._limites(), self._sin_comprobar())
        return "\n\n".join(secciones) + "\n"

    # Respuestas ---------------------------------------------------------------

    def _respuestas(self) -> str:
        return "\n\n".join((
            "# Rendimiento de café y cacao en Colombia: resultados",
            "1. **¿Cuánto aporta el clima?** " + self._respuesta_clima(),
            "2. **¿Qué otros datos ayudan?** " + self._respuesta_otros(),
            "3. **¿Sirve la ubicación para elegir dónde sembrar?** " + self._respuesta_ubicacion(),
            "R² mide qué parte de las diferencias de rendimiento se predice: 1 es perfecto y 0 "
            "equivale a predecir siempre el promedio. IC 95 % es el intervalo de confianza. Un "
            "aporte solo cuenta como demostrado si su intervalo no incluye el cero.",
        ))

    def _aporte(self, cultivo: str, modelo: str, esquema: str = esquemas.ANIOS_FUTUROS,
                recorte: str = base.TODO) -> pd.Series:
        return _elegir(self._t["aporte_clima.csv"], cultivo=cultivo, esquema=esquema,
                       subconjunto=recorte, con=_MODELOS_CLIMA[modelo]).iloc[0]

    def _respuesta_clima(self) -> str:
        filas = {(c, m): self._aporte(c, m) for c in config.CULTIVOS for m in _MODELOS_CLIMA}
        if any(f["ic_inf"] > 0 for f in filas.values()):
            inicio = "Algo, en al menos un cultivo, al predecir años futuros."
        else:
            inicio = "Nada demostrable al predecir años futuros."
        partes = [
            f"{_NOMBRE[c]} {_con_ic(filas[c, 'ridge'])} con ridge y "
            f"{_con_ic(filas[c, 'LightGBM'])} con LightGBM" for c in config.CULTIVOS]
        return (f"{inicio} Cambio de R² al añadir el clima al historial del municipio: "
                + "; ".join(partes) + ".")

    def _respuesta_otros(self) -> str:
        fnc = self._fnc("regla")
        return (
            f"{self._bloques_que_ayudan()} En café, corregir el dato del año anterior con la "
            f"producción nacional que publica la Federación cambia el R² de {_n(fnc['R2_sin'])} a "
            f"{_n(fnc['R2_con'])}: {_con_ic(fnc)}. Corrige el nivel del país en ese año, no "
            "distingue unos municipios de otros, y parte puede deberse a que las EVA se ajustan a "
            f"esa cifra. {self._fnc_en_modelos()}")

    def _fnc_en_modelos(self) -> str:
        """Qué pasa al dar la misma producción nacional a los modelos con historial."""
        filas = {"ridge": self._fnc("ridge"), "LightGBM": self._fnc("lgbm")}
        demostrados = [m for m, f in filas.items() if f["ic_inf"] > 0]
        inicio = (f"Añadida a los modelos, mejora {' y '.join(demostrados)}" if demostrados
                  else "Añadida a los modelos no hay mejora demostrable")
        return inicio + ": " + "; ".join(f"{m} {_con_ic(f)}" for m, f in filas.items()) + "."

    def _bloques_que_ayudan(self) -> str:
        """Bloques cuyo intervalo queda sobre cero con los dos modelos."""
        todo = _elegir(self._t["otros_datos.csv"], subconjunto=base.TODO)
        frases = []
        for cultivo in config.CULTIVOS:
            positivos = todo[(todo["cultivo"] == cultivo) & (todo["ic_inf"] > 0)]
            veces = positivos["bloque"].value_counts()
            ambos = sorted(veces.index[veces == todo["modelo"].nunique()])
            frases.append(
                f"en {_NOMBRE[cultivo]}, {', '.join(ambos)}" if ambos
                else f"en {_NOMBRE[cultivo]}, ninguno")
        return ("Bloques que mejoran la predicción de años futuros con los dos modelos: "
                + "; ".join(frases) + ".")

    def _fnc(self, modelo: str) -> pd.Series:
        """Aporte de la producción anual de la Federación con todos los años de prueba."""
        t = self._t["aporte_fnc.csv"]
        t = t[t["subconjunto"].str.startswith(base.TODO)]
        return _elegir(t, modelo=modelo, bloque=otros_datos.FNC_ANUAL).iloc[0]

    def _vecinos(self, cultivo: str, entrena: str = "viejo", evalua: str = "nuevo",
                 esquema: str = ubicacion.MUNICIPIO_NO_VISTO) -> pd.Series:
        return _elegir(self._t["ubicacion_validacion.csv"], cultivo=cultivo, entrena=entrena,
                       evalua=evalua, esquema=esquema, modelo=ubicacion.VECINOS).iloc[0]

    def _respuesta_ubicacion(self) -> str:
        frases = []
        for cultivo in config.CULTIVOS:
            f = self._vecinos(cultivo)
            if f["spearman_ic_inf"] <= 0:
                juicio = "los vecinos no sirven para elegir"
            elif f["R2"] <= 0:
                juicio = "solo como orientación gruesa: ordena zonas, pero no acierta el nivel"
            else:
                juicio = "sí, con el acierto que se indica"
            frases.append(
                f"En {_NOMBRE[cultivo]}, {juicio}. Correlación de orden "
                f"{_con_ic_orden(f)}, R² {_n(f['R2'])}; los municipios "
                f"señalados como altos rindieron {_n(f['tercio_alto'])} veces el promedio nacional "
                f"y los señalados como bajos, {_n(f['tercio_bajo'])}."
                + (self._alternativa(cultivo) if f["spearman_ic_inf"] <= 0 else ""))
        return (f"Prueba: decidir con {self._viejo} según los diez municipios vecinos y mirar qué "
                f"pasó en {self._nuevo}. " + " ".join(frases))

    def _alternativa(self, cultivo: str) -> str:
        """Mejor orden logrado por los otros modelos cuando los vecinos no ordenan."""
        otros = _elegir(self._t["ubicacion_validacion.csv"], cultivo=cultivo, entrena="viejo",
                        evalua="nuevo", esquema=ubicacion.MUNICIPIO_NO_VISTO)
        mejor = otros.loc[otros["spearman"].idxmax()]
        if mejor["spearman_ic_inf"] <= 0:
            return " Ningún otro modelo de ubicación ordenó las zonas."
        return (f" El mejor de los otros modelos ({mejor['modelo']}) apenas ordena: "
                f"{_con_ic_orden(mejor)}, con {_n(mejor['tercio_alto'])} frente a "
                f"{_n(mejor['tercio_bajo'])}. Es una señal débil, elegida entre varios modelos, y "
                "no basta para escoger un sitio.")

    # Auditoría ----------------------------------------------------------------

    def _auditoria(self) -> str:
        t = self._t["auditoria_por_anio.csv"]
        excluidos = self._t["registros_excluidos.csv"]
        fnc = self._t["eva_vs_fnc.csv"].dropna().set_index("anio")["EVA/FNC"]
        filas = [
            (_NOMBRE[f.cultivo], f.anio, _n(f.pct_repite_rend, 0), _n(f.pct_mismo_factor, 0),
             _n(f.factor_mediano), _n(f.correl_anio_anterior),
             "sí" if f.ajuste_uniforme else "")
            for f in t.itertuples()]
        motivos = excluidos.groupby(["cultivo", "motivo"]).size()
        return "\n\n".join((
            "## Calidad de los datos",
            "Las EVA son la única fuente municipal de rendimiento y tienen problemas de origen que "
            "no se pueden arreglar. Limitan lo que cualquier modelo puede aprender: un valor "
            "copiado hace que «repetir el año anterior» parezca acertar.",
            f"- Se usan {self._pares()} pares de municipio y año con dato el año "
            f"anterior. Se descartaron {len(excluidos)} registros: "
            + "; ".join(f"{_NOMBRE[c]}, {m}: {n}" for (c, m), n in motivos.items()) + ".",
            f"- Café: el total de las EVA fue entre {_n(fnc.loc[:2012].min())} y "
            f"{_n(fnc.loc[:2012].max())} veces el de la Federación en {self._inicio}-2012, y entre "
            f"{_n(fnc.loc[2013:].min())} y {_n(fnc.loc[2013:].max())} desde 2013. Las dos series están en "
            "la misma unidad, café verde, aunque la nueva diga «pergamino».",
            "Porcentaje de municipios que repite el rendimiento del año anterior, porcentaje que "
            "cambia por el mismo factor (±1 %) y correlación con el año anterior:",
            _tabla(("Cultivo", "Año", "% repite", "% mismo factor", "Factor mediano",
                    "Correlación", "Ajuste uniforme"), filas),
        ))

    def _pares(self) -> int:
        m = self._t["metricas.csv"]
        return int(_elegir(m, esquema=esquemas.ALEATORIA, modelo=aporte_clima.LGBM_C)["n"].sum())

    # Clima --------------------------------------------------------------------

    def _clima(self) -> str:
        aportes = self._t["aporte_clima.csv"]
        filas = [
            (_NOMBRE[f["cultivo"]], f["esquema"], f["subconjunto"], f["con"], _n(f["R2_sin"]),
             _n(f["R2_con"]), _con_ic(f), _lectura(f))
            for _, f in aportes.iterrows()]
        return "\n\n".join((
            "## 1. Clima",
            f"Modelos que predicen años futuros (prueba {config.PRIMER_ANIO_PRUEBA}-{self._fin}, "
            "entrenando solo con años "
            "anteriores):",
            self._metricas(esquemas.ANIOS_FUTUROS),
            "Aporte del clima en cada forma de validar:",
            _tabla(("Cultivo", "Validación", "Años", "Modelo con clima", "R² sin", "R² con",
                    "Cambio", "Lectura"), filas),
            "En los municipios nunca vistos, el modelo sí conoce otros municipios del mismo año. "
            "Por eso el clima puede ayudarle a reconocer si fue un año bueno o malo para el país, "
            "algo que no se sabe al predecir un año futuro.",
            self._placebo(), self._panel(), self._sensibilidad(), self._aleatoria(),
        ))

    def _metricas(self, esquema: str) -> str:
        t = _elegir(self._t["metricas.csv"], esquema=esquema)
        return _tabla(("Cultivo", "Modelo", "n", "R²", "RMSE", "MAE"), [
            (_NOMBRE[f.cultivo], f.modelo, f.n, _n(f.R2), _n(f.RMSE, 3), _n(f.MAE, 3))
            for f in t.itertuples()])

    def _placebo(self) -> str:
        t = self._t["placebo_lgbm.csv"]
        frases = []
        for cultivo in config.CULTIVOS:
            propio = t[t["cultivo"] == cultivo]
            real = propio.loc[propio["semilla"].isna(), "R2"].iloc[0]
            azar = propio.loc[propio["semilla"].notna(), "R2"]
            frases.append(
                f"{_NOMBRE[cultivo]}, R² {_n(real, 3)} con el clima real y {_n(azar.median(), 3)} "
                f"de mediana (de {_n(azar.min(), 3)} a {_n(azar.max(), 3)}) con años barajados; el "
                f"real supera a {int((azar < real).sum())} de {len(azar)}")
        return "**Placebo.** Mismo modelo con el clima de otros años: " + "; ".join(frases) + "."

    def _panel(self) -> str:
        t = self._t["panel_efectos_fijos.csv"]
        filas = [
            (_NOMBRE[f.cultivo], f.efectos_fijos, _n(f.R2_dentro, 3),
             _n(f.R2_barajado_mediana, 3), _n(f.R2_barajado_p95, 3), _n(f.p_valor, 3))
            for f in t.itertuples()]
        return "\n\n".join((
            "**Panel: señal nacional o local.** Parte de la variación que explica el clima dentro "
            "de la muestra. Con efecto de año solo queda la diferencia entre municipios en un "
            "mismo año. Si el valor no supera al de años barajados, no hay señal:",
            _tabla(("Cultivo", "Efectos fijos", "R² dentro", "Barajado, mediana",
                    "Barajado, percentil 95", "p"), filas)))

    def _sensibilidad(self) -> str:
        filas = [
            (_NOMBRE[f["cultivo"]], f["con"], f["variante"], _n(f["R2_sin"]), _n(f["R2_con"]),
             _con_ic(f))
            for _, f in self._t["sensibilidad_hiperparametros.csv"].iterrows()]
        return "\n\n".join((
            "**Otros hiperparámetros.** Aporte del clima en años futuros:",
            _tabla(("Cultivo", "Modelo", "Variante", "R² sin", "R² con", "Cambio"), filas)))

    def _aleatoria(self) -> str:
        t = _elegir(self._t["metricas.csv"], modelo=aporte_clima.LGBM_C).set_index(
            ["cultivo", "esquema"])["R2"]
        frases = [
            f"{_NOMBRE[c]}, {_n(t[c, esquemas.ALEATORIA])} frente a "
            f"{_n(t[c, esquemas.ANIOS_FUTUROS])}" for c in config.CULTIVOS]
        return ("**Cuánto engaña la división aleatoria.** R² de LightGBM con solo clima al mezclar "
                "filas al azar, frente al de años futuros: " + "; ".join(frases) + ".")

    # Otros datos --------------------------------------------------------------

    def _otros(self) -> str:
        todo = _elegir(self._t["otros_datos.csv"], subconjunto=base.TODO)
        bloques = [
            (_NOMBRE[f["cultivo"]], f["bloque"], f["modelo"], _con_ic(f), _lectura(f))
            for _, f in todo.sort_values(["cultivo", "bloque", "modelo"]).iterrows()]
        fnc = [
            (f["subconjunto"], f["modelo"], f["bloque"], _n(f["R2_sin"]), _n(f["R2_con"]),
             _con_ic(f), _lectura(f))
            for _, f in self._t["aporte_fnc.csv"].iterrows()]
        return "\n\n".join((
            "## 2. Otros datos abiertos",
            "Cambio de R² en años futuros al añadir cada bloque, por separado, al historial. Son "
            f"{len(bloques)} comparaciones: por azar, alguna puede salir distinta de cero.",
            _tabla(("Cultivo", "Bloque", "Modelo", "Cambio", "Lectura"), bloques),
            "**Producción nacional de café.** Usa solo la producción de la Federación del año y "
            "los totales del año anterior, que se conocen antes de publicarse la EVA. Se evalúa "
            "desde 2014, primer año con las dos fuentes de acuerdo el año anterior. `regla` es "
            "repetir el rendimiento del año anterior.",
            _tabla(("Años", "Modelo", "Bloque", "R² sin", "R² con", "Cambio", "Lectura"), fnc),
            "Desde 2013 el total de las EVA coincide casi exactamente con el de la Federación. "
            "Parte de esta mejora puede reflejar que las EVA se ajustan a esa cifra, y no una "
            "predicción de la cosecha de cada municipio.",
        ))

    # Ubicación ----------------------------------------------------------------

    def _ubicacion(self) -> str:
        t = self._t["ubicacion_validacion.csv"]
        filas = []
        for _, f in t[t["evalua"] != "viejo"].iterrows():
            ordena = pd.notna(f["spearman"])
            filas.append((
                _NOMBRE[f["cultivo"]], f"{f['entrena']} → {f['evalua']}", f["esquema"],
                f["modelo"], _n(f["R2"]),
                _con_ic_orden(f) if ordena else "",
                _n(f["tercio_bajo"]) if ordena else "", _n(f["tercio_alto"]) if ordena else ""))
        frases = []
        for cultivo in config.CULTIVOS:
            f = self._vecinos(cultivo)
            frases.append(f"{_n(f['pct_alto_acertado'], 0)} % en {_NOMBRE[cultivo]}")
        return "\n\n".join((
            "## 3. Ubicación",
            "Rendimiento relativo al promedio nacional de cada año, promediado por municipio. "
            f"«Viejo» es {self._viejo} y «nuevo», {self._nuevo}. La prueba que se parece a decidir una "
            "siembra es viejo → nuevo. Las columnas de tercios dan el rendimiento relativo real "
            "de los municipios que el modelo puso en el tercio más bajo y en el más alto.",
            _tabla(("Cultivo", "Entrena → evalúa", "Validación", "Modelo", "R²", "Spearman",
                    "Tercio bajo", "Tercio alto"), filas),
            "De los municipios señalados como altos con los vecinos, viejo → nuevo, acabaron en el "
            "tercio alto " + " y ".join(frases) + "; por azar sería 33 %.",
            "La app muestra una clase de zona solo si el intervalo de Spearman de esa prueba queda "
            "sobre cero. La regla original exigía además R² mayor que cero y se cambió después de "
            "ver los resultados; el motivo está en DECISIONES.md.",
        ))

    # Límites ------------------------------------------------------------------

    def _limites(self) -> str:
        return "\n".join((
            "## Límites", "",
            "- Los rendimientos son estimaciones municipales reportadas, no mediciones en lotes.",
            "- En 2019 cambió el sistema de reporte. No se puede separar un cambio real de uno de "
            "método, y eso afecta a la comparación viejo → nuevo.",
            "- El clima es el de la cabecera municipal. NASA POWER usa celdas de unos 50 km, que en "
            "la montaña mezclan altitudes muy distintas. Que no aporte aquí no significa que el "
            "clima no afecte al cultivo.",
            f"- Se dispone de pocos años: {self._fin - self._inicio + 1} de rendimiento y "
            f"{self._fin - config.PRIMER_ANIO_PRUEBA + 1} de prueba. El clima cambia casi "
            "igual en todo el país, así que la muestra efectiva es pequeña.",
            "- El calendario de cosechas solo existe para los años recientes y se aplicó a todos.",
            "- El rendimiento no dice nada de costos, calidad, precios ni acceso."))

    def _atipicos(self) -> list[str]:
        """Años con muchos municipios muy por debajo de sus años vecinos."""
        t = self._t["valores_atipicos.csv"]
        lineas = []
        for (cultivo, anio), g in t.groupby(["cultivo", "anio"]):
            if len(g) >= _MINIMO_ATIPICOS:
                lineas.append(
                    f"- Si son errores las cifras de {_NOMBRE[cultivo]} de {anio} en {len(g)} "
                    f"municipios: su rendimiento (mediana) es {_n(g['razon'].median())} veces el "
                    "menor de los años anterior y siguiente. Se conservaron.")
        return lineas

    def _sin_comprobar(self) -> str:
        lineas = [
            "## Lo que no se pudo comprobar", "",
            "- Por qué se repiten o se ajustan los valores: las fuentes no lo documentan.",
            *self._atipicos(),
            "- La edad y la variedad de los cultivos, que influyen mucho en el rendimiento: no hay "
            "datos abiertos por municipio y año.",
            "- El acierto dentro de un municipio: no hay datos por lote.",
            "- El crédito FINAGRO empieza en 2020, así que su prueba usa muy pocos años."]
        lineas += [f"- No se pudo descargar {n}; se siguió sin esa fuente." for n in self._fallos]
        lineas += [f"- No se pudo actualizar {n}; se usó la copia anterior." for n in self._viejas]
        return "\n".join(lineas)


def redactar(rutas: config.Rutas, tablas: dict[str, pd.DataFrame]) -> str:
    """Texto del informe, con las fuentes que fallaron en la última descarga."""
    fallos, viejas = (
        json.loads((rutas.crudos / a).read_text(encoding="utf-8"))
        for a in (descarga.ARCHIVO_FALLOS, descarga.ARCHIVO_SIN_ACTUALIZAR))
    return Informe(tablas, fallos, viejas).texto()


def escribir(rutas: config.Rutas, tablas: dict[str, pd.DataFrame]) -> None:
    """Escribe el informe en la raíz del proyecto."""
    rutas.informe.write_text(redactar(rutas, tablas), encoding="utf-8", newline="\n")
