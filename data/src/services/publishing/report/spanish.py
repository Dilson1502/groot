"""Translate the texts that the code writes in the research.

The keys are the English texts of the code. A test fails when one of them has no
version here, or when a version belongs to a text that no longer exists. The
rest of the document is in `research.es.md`.
"""

from collections.abc import Mapping
import types

# Translate the sentences, with the names of their values in braces.
TEXTS: Mapping[str, str] = types.MappingProxyType({
    "none": "ninguno",
    "in {crop}, {items}": "en {crop}, {items}",
    "{value} (95% CI: {low} to {high})": (
        "{value} (IC del 95%: {low} a {high})"
    ),
    # Translate what is said about climate.
    "Something, in at least one crop, when predicting future years.": (
        "Algo, en al menos un cultivo, al predecir años futuros."
    ),
    "Nothing that can be proven when predicting future years.": (
        "Nada que se pueda demostrar al predecir años futuros."
    ),
    "{crop} {ridge} with ridge and {lightgbm} with LightGBM": (
        "{crop}, {ridge} con ridge y {lightgbm} con LightGBM"
    ),
    "Change in R² when climate is added to the history of the municipality: "
    "{parts}.": (
        "Cambio en R² al agregar el clima a la historia del municipio: {parts}."
    ),
    "{crop} with {model}": "{crop} con {model}",
    "it improves the prediction of {cases}.": (
        "mejora la predicción de {cases}."
    ),
    "no improvement in future years could be proven for coffee or cocoa, with "
    "either of the two models.": (
        "no se pudo demostrar una mejora en años futuros, ni en café ni en "
        "cacao, con ninguno de los dos modelos."
    ),
    "{crop}, R² {actual} with the real climate and a median of {median} ({low} "
    "to {high}) with shuffled years; the real one beats {beaten} of {total}": (
        "{crop}, R² de {actual} con el clima real y una mediana de {median} "
        "({low} a {high}) con los años barajados; el real supera a {beaten} de "
        "{total}"
    ),
    "**Placebo.** Same model with the climate of other years: {parts}.": (
        "**Placebo.** El mismo modelo con el clima de otros años: {parts}."
    ),
    "in {crop}, {random} with the random split and {future} in future years": (
        "en {crop}, {random} con la división al azar y {future} en años futuros"
    ),
    # Translate what is said about other open data.
    "Blocks that improve the prediction of future years with both models: "
    "{crops}.": (
        "Bloques que mejoran la predicción de años futuros con ambos modelos: "
        "{crops}."
    ),
    "In coffee, correcting the previous year's value with the national "
    "production published by the Federation changes R² from {without} to "
    "{with_block}: {change}. It corrects the level of the country in that "
    "year, it does not tell municipalities apart, and part of it may come from "
    "the EVA being adjusted to that figure.": (
        "En café, corregir el valor del año anterior con la producción "
        "nacional que publica la Federación cambia el R² de {without} a "
        "{with_block}: {change}. Esa corrección ajusta el nivel del país en "
        "ese año, no distingue entre municipios, y parte de ella puede deberse "
        "a que las EVA se ajustan a esa cifra."
    ),
    "Correcting the coffee yield of the previous year with the national "
    "production of the Federation changes R² by {change}.": (
        "Corregir el rendimiento del café del año anterior con la producción "
        "nacional de la Federación cambia el R² en {change}."
    ),
    "Added to the models, it improves ridge and LightGBM: {parts}.": (
        "Agregada a los modelos, mejora ridge y LightGBM: {parts}."
    ),
    "Added to the models, it improves {model}: {parts}.": (
        "Agregada a los modelos, mejora {model}: {parts}."
    ),
    "Added to the models, there is no provable improvement: {parts}.": (
        "Agregada a los modelos, no hay una mejora demostrable: {parts}."
    ),
    # Translate what is said about location.
    "in {crop}, the ten nearest municipalities cannot be proven to put the "
    "zones in order": (
        "en {crop}, no se pudo demostrar que los diez municipios más cercanos "
        "ordenen las zonas"
    ),
    "in {crop}, the ten nearest municipalities put the zones in order, but do "
    "not get their level right": (
        "en {crop}, los diez municipios más cercanos ordenan las zonas, pero "
        "no aciertan su nivel"
    ),
    "in {crop}, the ten nearest municipalities give the order and the level of "
    "the zones": (
        "en {crop}, los diez municipios más cercanos dan el orden y el nivel "
        "de las zonas"
    ),
    "Test: decide with {old} from the ten neighboring municipalities and look "
    "at what happened in {new}.": (
        "Prueba: decidir con los datos de {old} de los diez municipios vecinos "
        "y mirar qué pasó en {new}."
    ),
    "the neighbors do not help to choose": "los vecinos no ayudan a elegir",
    "only as rough guidance: it ranks zones but misses the level": (
        "solo como orientación general: los vecinos ordenan las zonas, pero no "
        "aciertan el nivel"
    ),
    "yes, with the accuracy shown here": (
        "los vecinos sí ayudan, con la precisión que se muestra aquí"
    ),
    "In {crop}, {verdict}. Rank correlation {rank}, R² {r2}; the "
    "municipalities marked as high yielded {high} times the national mean and "
    "those marked as low, {low}.": (
        "En {crop}, {verdict}. Correlación de orden de {rank} y R² de {r2}; "
        "los municipios marcados como altos rindieron {high} veces el promedio "
        "nacional y los marcados como bajos, {low}."
    ),
    "No other location model ranked the zones.": (
        "Ningún otro modelo de ubicación ordenó las zonas."
    ),
    "The best of the other models ({model}) barely ranks: {rank}, with {high} "
    "against {low}. It is a weak signal, picked among several models, and is "
    "not enough to choose a site.": (
        "El mejor de los otros modelos ({model}) apenas ordena: {rank}, con "
        "{high} frente a {low}. Es una señal débil, escogida entre varios "
        "modelos, y no alcanza para elegir un sitio."
    ),
    # Forecast.
    "Only as a range. Test: predict each year with the earlier ones and give a "
    "range that should contain {nominal}% of the yields.": (
        "Solo como un rango. Prueba: predecir cada año con los anteriores y "
        "dar un rango que debería contener el {nominal}% de los rendimientos."
    ),
    "In {crop}, it contained {coverage}% of the yields, and {worst}% in the "
    "worst year ({year}); the central value improves on repeating the previous "
    "year (change in R² {change}).": (
        "En {crop}, contuvo el {coverage}% de los rendimientos, y el {worst}% "
        "en el peor año ({year}); el valor central es mejor que repetir el año "
        "anterior (cambio en R² de {change})."
    ),
    "In {crop}, it contained {coverage}% of the yields, and {worst}% in the "
    "worst year ({year}); the central value does not provably improve on "
    "repeating the previous year (change in R² {change}).": (
        "En {crop}, contuvo el {coverage}% de los rendimientos, y el {worst}% "
        "en el peor año ({year}); no se ha demostrado que el valor central sea "
        "mejor que repetir el año anterior (cambio en R² de {change})."
    ),
    "{n} in {crop} (between {low}% and {high}%)": (
        "{n} en {crop} (entre {low}% y {high}%)"
    ),
    "The years ahead that can be shown, with the share of yields that their "
    "ranges contained: {parts}.": (
        "Los años hacia adelante que se pueden mostrar, con el porcentaje de "
        "rendimientos que sus rangos contuvieron: {parts}."
    ),
    # Translate the comparison of two municipalities.
    "{score} in {crop} (it can be used to name a favorite)": (
        "{score} en {crop} (sirve para nombrar un favorito)"
    ),
    "{score} in {crop} (it cannot be used to name a favorite)": (
        "{score} en {crop} (no sirve para nombrar un favorito)"
    ),
    "Between two municipalities, choosing the one with the higher central "
    "value for the next year scores, where guessing gives 50 and always being "
    "right gives 100: {parts}.": (
        "Entre dos municipios, elegir el de mayor valor central para el año "
        "siguiente obtiene este puntaje, donde adivinar da 50 y acertar "
        "siempre da 100: {parts}."
    ),
    "the model is provably better in: {cases}.": (
        "está demostrado que el modelo elige mejor en: {cases}."
    ),
    "the model is not proven to choose better. Its scores tell how much the "
    "past separates two municipalities, not that it adds something.": (
        "no se ha demostrado que el modelo elija mejor. Sus puntajes dicen "
        "cuánto separa el pasado a dos municipios, no que el modelo aporte "
        "algo más."
    ),
    "{crop} at {n} year": "{crop} a {n} año",
    "{crop} at {n} years": "{crop} a {n} años",
    # Translate what is said about the data.
    "In the last run, every source was downloaded without problems.": (
        "En la última ejecución, todas las fuentes se descargaron sin "
        "problemas."
    ),
    "not available, {names}": "no disponibles, {names}",
    "earlier copy used, {files}": "se usó la copia anterior, {files}",
    "Problems in the last run: {parts}.": (
        "Problemas en la última ejecución: {parts}."
    ),
    "{crop}, department {department}, {year} ({n} records)": (
        "{crop}, departamento {department}, {year} ({n} registros)"
    ),
    "{year} in {crop}, with {pct}%": "{year} en {crop}, con {pct}%",
    # Translate what is said about the training.
    "Training rows, {crop}": "Filas de entrenamiento, {crop}",
    "Tested rows, {crop}": "Filas probadas, {crop}",
    "Splits, {crop}": "Divisiones, {crop}",
    "{n} year before": "{n} año antes",
    "{n} years before": "{n} años antes",
})

# Translate the names and the headers of the tables.
NAMES: Mapping[str, str] = types.MappingProxyType({
    "coffee": "café",
    "cocoa": "cacao",
    "yes": "sí",
    "no": "no",
    # Translate the headers.
    "Crop": "Cultivo",
    "Years ahead": "Años hacia adelante",
    "Tested years": "Años probados",
    "% in wide range": "% en el rango amplio",
    "Worst year": "Peor año",
    "Mean width, t/ha": "Ancho medio, t/ha",
    "Pinball loss": "Pérdida pinball",
    "Loss, last yield": "Pérdida, último rendimiento",
    "Loss, country": "Pérdida, país",
    "Meets the rule": "Cumple la regla",
    "Shown": "Se muestra",
    "Score of the forecast": "Puntaje de la predicción",
    "Score of the simple rule": "Puntaje de la regla simple",
    "Favorite named": "Se nombra favorito",
    "Reason": "Razón",
    "LightGBM": "LightGBM",
    "Trees": "Árboles",
    "Leaves": "Hojas",
    "Fewest rows in a leaf": "Mínimo de filas por hoja",
    "Rows": "Filas",
    "Municipalities": "Municipios",
    "Departments": "Departamentos",
    "Years": "Años",
    "Tested year": "Año probado",
    "Trains with": "Entrena con",
    "Test": "Prueba",
    "Trained models": "Modelos entrenados",
    "To forecast a year, trains with yields until": (
        "Para predecir un año, entrena con rendimientos hasta"
    ),
    "Forecast years": "Años predichos",
    "Years with a tested range": "Años con un rango probado",
    "Experiment": "Experimento",
    "Total": "Total",
    # Translate the reasons to discard a record.
    "no harvested area": "sin área cosechada",
    "no production": "sin producción",
    "department and year with yields multiplied by ~10": (
        "departamento y año con rendimientos multiplicados por ~10"
    ),
    "yield above 3 t/ha": "rendimiento mayor de 3 t/ha",
    # Translate the versions of the hyperparameters.
    "used": "usado",
    "simpler": "más simple",
    "more complex": "más complejo",
    "less regularized": "menos regularizado",
    "more regularized": "más regularizado",
    # Translate the tests.
    "future years": "años futuros",
    "unseen municipality, with its own history": (
        "municipio no visto, con su propia historia"
    ),
    "unseen municipality, without history": "municipio no visto, sin historia",
    "unseen department, with its own history": (
        "departamento no visto, con su propia historia"
    ),
    "unseen department, without history": "departamento no visto, sin historia",
    "random split": "división al azar",
    # Translate the models.
    "ridge: history": "ridge: historia",
    "ridge: history+climate": "ridge: historia+clima",
    "lgbm: history": "lgbm: historia",
    "lgbm: history+climate+ENSO": "lgbm: historia+clima+ENSO",
    "lgbm: climate only": "lgbm: solo clima",
    "FE panel + climate": "panel de efectos fijos + clima",
    "ridge: location": "ridge: ubicación",
    "ridge: location+climate": "ridge: ubicación+clima",
    "lgbm: location": "lgbm: ubicación",
    "lgbm: location+climate+ENSO": "lgbm: ubicación+clima+ENSO",
    "baseline: national mean": "regla simple: promedio nacional",
    "ridge: coordinates and elevation": "ridge: coordenadas y altitud",
    "lgbm: coordinates and elevation": "lgbm: coordenadas y altitud",
    "lgbm: coordinates, elevation, suitability and mean climate": (
        "lgbm: coordenadas, altitud, aptitud y clima medio"
    ),
    "the municipality itself, earlier": "el mismo municipio, antes",
    # Translate the blocks of other open data.
    "ENSO (ONI)": "ENSO (ONI)",
    "CHIRPS rainfall": "lluvia de CHIRPS",
    "UPRA suitability": "aptitud de la UPRA",
    "Agrosavia soils": "suelos de AGROSAVIA",
    "FINAGRO credit": "crédito de FINAGRO",
    "prices": "precios",
    "coffee plantation technology": "tecnología de los cafetales",
    "mean climate of the site": "clima medio del sitio",
    # Translate the experiments.
    "Climate, in the six tests": "Clima, en las seis pruebas",
    "Climate, retrained without doubtful years": (
        "Clima, reentrenado sin los años dudosos"
    ),
    "Variants of the hyperparameters": "Variantes de los hiperparámetros",
    "Placebo": "Placebo",
    "Other open data": "Otros datos abiertos",
    "National production": "Producción nacional",
    "Location": "Ubicación",
    "Forecast of the next year, three methods": (
        "Predicción del año siguiente, tres métodos"
    ),
    "Forecast of several years": "Predicción de varios años",
    # Translate the sources, for when a download fails.
    "datos.gov.co": "datos.gov.co",
    "soils and credit": "suelos y crédito",
    "NASA POWER": "NASA POWER",
    "CHIRPS v3": "CHIRPS v3",
    "NOAA ONI": "ONI de la NOAA",
    "SRTM elevation": "altitud SRTM",
    "Natural Earth outline": "contorno de Natural Earth",
    "Coffee Federation": "Federación Nacional de Cafeteros",
    "World Bank prices": "precios del Banco Mundial",
})
