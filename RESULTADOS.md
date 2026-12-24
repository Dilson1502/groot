# Rendimiento de café y cacao en Colombia: resultados

1. **¿Cuánto aporta el clima?** Nada demostrable al predecir años futuros. Cambio de R² al añadir el clima al historial del municipio: café -0.022 (IC 95 %: -0.071 a 0.021) con ridge y -0.032 (IC 95 %: -0.126 a 0.046) con LightGBM; cacao -0.007 (IC 95 %: -0.017 a 0.002) con ridge y -0.013 (IC 95 %: -0.045 a 0.018) con LightGBM.

2. **¿Qué otros datos ayudan?** Bloques que mejoran la predicción de años futuros con los dos modelos: en café, ninguno; en cacao, ninguno. En café, corregir el dato del año anterior con la producción nacional que publica la Federación cambia el R² de 0.27 a 0.34: 0.080 (IC 95 %: 0.014 a 0.172). Corrige el nivel del país en ese año, no distingue unos municipios de otros, y parte puede deberse a que las EVA se ajustan a esa cifra. Añadida a los modelos no hay mejora demostrable: ridge 0.000 (IC 95 %: -0.021 a 0.017); LightGBM 0.002 (IC 95 %: -0.097 a 0.087).

3. **¿Sirve la ubicación para elegir dónde sembrar?** Prueba: decidir con 2007-2018 según los diez municipios vecinos y mirar qué pasó en 2019-2025. En café, solo como orientación gruesa: ordena zonas, pero no acierta el nivel. Correlación de orden 0.36 (IC 95 %: 0.19 a 0.48), R² -0.09; los municipios señalados como altos rindieron 1.04 veces el promedio nacional y los señalados como bajos, 0.89. En cacao, los vecinos no sirven para elegir. Correlación de orden 0.11 (IC 95 %: -0.02 a 0.21), R² -0.41; los municipios señalados como altos rindieron 1.03 veces el promedio nacional y los señalados como bajos, 0.97. El mejor de los otros modelos (ridge: coordenadas y altitud) apenas ordena: 0.18 (IC 95 %: 0.09 a 0.24), con 1.03 frente a 0.94. Es una señal débil, elegida entre varios modelos, y no basta para escoger un sitio.

R² mide qué parte de las diferencias de rendimiento se predice: 1 es perfecto y 0 equivale a predecir siempre el promedio. IC 95 % es el intervalo de confianza. Un aporte solo cuenta como demostrado si su intervalo no incluye el cero.

## Calidad de los datos

Las EVA son la única fuente municipal de rendimiento y tienen problemas de origen que no se pueden arreglar. Limitan lo que cualquier modelo puede aprender: un valor copiado hace que «repetir el año anterior» parezca acertar.

- Se usan 19810 pares de municipio y año con dato el año anterior. Se descartaron 543 registros: cacao, sin producción: 25; cacao, sin área cosechada: 410; café, departamento y año con rendimientos multiplicados por ~10: 13; café, sin producción: 4; café, sin área cosechada: 91.

- Café: el total de las EVA fue entre 1.09 y 1.51 veces el de la Federación en 2007-2012, y entre 0.95 y 1.05 desde 2013. Las dos series están en la misma unidad, café verde, aunque la nueva diga «pergamino».

Porcentaje de municipios que repite el rendimiento del año anterior, porcentaje que cambia por el mismo factor (±1 %) y correlación con el año anterior:

| Cultivo | Año | % repite | % mismo factor | Factor mediano | Correlación | Ajuste uniforme |
| --- | --- | --- | --- | --- | --- | --- |
| cacao | 2008 | 28 | 30 | 1.00 | 0.65 |  |
| cacao | 2009 | 36 | 35 | 1.00 | 0.61 |  |
| cacao | 2010 | 35 | 34 | 1.00 | 0.65 |  |
| cacao | 2011 | 40 | 39 | 1.00 | 0.70 |  |
| cacao | 2012 | 37 | 38 | 1.00 | 0.64 |  |
| cacao | 2013 | 42 | 43 | 1.00 | 0.67 |  |
| cacao | 2014 | 53 | 54 | 1.00 | 0.83 |  |
| cacao | 2015 | 51 | 50 | 1.00 | 0.75 |  |
| cacao | 2016 | 48 | 48 | 1.00 | 0.77 |  |
| cacao | 2017 | 55 | 55 | 1.00 | 0.84 |  |
| cacao | 2018 | 68 | 68 | 1.00 | 0.92 |  |
| cacao | 2019 | 18 | 18 | 1.00 | 0.03 |  |
| cacao | 2020 | 42 | 43 | 1.00 | 0.46 |  |
| cacao | 2021 | 34 | 34 | 1.00 | 0.37 |  |
| cacao | 2022 | 50 | 50 | 1.00 | 0.68 |  |
| cacao | 2023 | 70 | 70 | 1.00 | 0.79 |  |
| cacao | 2024 | 86 | 86 | 1.00 | 0.73 |  |
| cacao | 2025 | 70 | 70 | 1.00 | 0.81 |  |
| café | 2008 | 26 | 29 | 1.00 | 0.80 |  |
| café | 2009 | 17 | 9 | 0.96 | 0.75 |  |
| café | 2010 | 31 | 33 | 1.00 | 0.77 |  |
| café | 2011 | 22 | 5 | 0.93 | 0.69 |  |
| café | 2012 | 24 | 25 | 1.00 | 0.42 |  |
| café | 2013 | 3 | 5 | 0.93 | 0.42 |  |
| café | 2014 | 0 | 89 | 1.08 | 0.99 | sí |
| café | 2015 | 1 | 5 | 1.27 | 0.44 |  |
| café | 2016 | 2 | 93 | 1.03 | 0.99 | sí |
| café | 2017 | 2 | 4 | 0.98 | 0.33 |  |
| café | 2018 | 2 | 83 | 1.02 | 1.00 | sí |
| café | 2019 | 1 | 3 | 1.16 | 0.18 |  |
| café | 2020 | 4 | 55 | 0.92 | 0.41 | sí |
| café | 2021 | 0 | 18 | 0.91 | 0.28 |  |
| café | 2022 | 3 | 7 | 0.87 | 0.53 |  |
| café | 2023 | 5 | 5 | 0.98 | 0.59 |  |
| café | 2024 | 3 | 71 | 1.24 | 0.78 | sí |
| café | 2025 | 58 | 61 | 1.00 | 0.91 |  |

## 1. Clima

Modelos que predicen años futuros (prueba 2013-2025, entrenando solo con años anteriores):

| Cultivo | Modelo | n | R² | RMSE | MAE |
| --- | --- | --- | --- | --- | --- |
| café | base: año anterior | 7913 | 0.28 | 0.266 | 0.175 |
| café | base: promedio histórico | 7913 | -0.08 | 0.326 | 0.249 |
| café | ridge: historial | 7913 | 0.33 | 0.256 | 0.189 |
| café | ridge: historial+clima | 7913 | 0.31 | 0.260 | 0.193 |
| café | lgbm: historial | 7913 | 0.31 | 0.262 | 0.192 |
| café | lgbm: historial+clima+ENSO | 7913 | 0.27 | 0.267 | 0.190 |
| café | lgbm: solo clima | 7913 | -0.06 | 0.324 | 0.244 |
| café | panel EF + clima | 7913 | -0.01 | 0.315 | 0.238 |
| cacao | base: año anterior | 6880 | 0.36 | 0.151 | 0.073 |
| cacao | base: promedio histórico | 6880 | 0.08 | 0.181 | 0.129 |
| cacao | ridge: historial | 6880 | 0.45 | 0.141 | 0.089 |
| cacao | ridge: historial+clima | 6880 | 0.44 | 0.142 | 0.091 |
| cacao | lgbm: historial | 6880 | 0.42 | 0.145 | 0.091 |
| cacao | lgbm: historial+clima+ENSO | 6880 | 0.40 | 0.146 | 0.093 |
| cacao | lgbm: solo clima | 6880 | 0.04 | 0.186 | 0.135 |
| cacao | panel EF + clima | 6880 | 0.07 | 0.182 | 0.130 |

Aporte del clima en cada forma de validar:

| Cultivo | Validación | Años | Modelo con clima | R² sin | R² con | Cambio | Lectura |
| --- | --- | --- | --- | --- | --- | --- | --- |
| café | años futuros | todo | ridge: historial+clima | 0.33 | 0.31 | -0.022 (IC 95 %: -0.071 a 0.021) | no se distingue de cero |
| café | años futuros | todo | lgbm: historial+clima+ENSO | 0.31 | 0.27 | -0.032 (IC 95 %: -0.126 a 0.046) | no se distingue de cero |
| café | años futuros | sin 2019 | ridge: historial+clima | 0.35 | 0.33 | -0.021 (IC 95 %: -0.073 a 0.028) | no se distingue de cero |
| café | años futuros | sin 2019 | lgbm: historial+clima+ENSO | 0.35 | 0.31 | -0.036 (IC 95 %: -0.135 a 0.042) | no se distingue de cero |
| café | años futuros | 2013-2018 | ridge: historial+clima | 0.44 | 0.43 | -0.006 (IC 95 %: -0.022 a 0.028) | no se distingue de cero |
| café | años futuros | 2013-2018 | lgbm: historial+clima+ENSO | 0.42 | 0.28 | -0.138 (IC 95 %: -0.267 a 0.010) | no se distingue de cero |
| café | años futuros | 2019-2025 | ridge: historial+clima | 0.25 | 0.22 | -0.032 (IC 95 %: -0.119 a 0.036) | no se distingue de cero |
| café | años futuros | 2019-2025 | lgbm: historial+clima+ENSO | 0.22 | 0.25 | 0.029 (IC 95 %: -0.041 a 0.083) | no se distingue de cero |
| café | años futuros | sin años de ajuste uniforme | ridge: historial+clima | 0.25 | 0.23 | -0.025 (IC 95 %: -0.048 a -0.002) | empeora |
| café | años futuros | sin años de ajuste uniforme | lgbm: historial+clima+ENSO | 0.24 | 0.23 | -0.012 (IC 95 %: -0.094 a 0.050) | no se distingue de cero |
| café | municipio nunca visto, con historial propio | todo | ridge: historial+clima | 0.47 | 0.50 | 0.026 (IC 95 %: 0.003 a 0.055) | mejora |
| café | municipio nunca visto, con historial propio | todo | lgbm: historial+clima+ENSO | 0.59 | 0.62 | 0.034 (IC 95 %: 0.021 a 0.052) | mejora |
| café | municipio nunca visto, sin historial | todo | ridge: ubicación+clima | 0.05 | 0.14 | 0.094 (IC 95 %: 0.051 a 0.142) | mejora |
| café | municipio nunca visto, sin historial | todo | lgbm: ubicación+clima+ENSO | 0.09 | 0.35 | 0.252 (IC 95 %: 0.192 a 0.328) | mejora |
| café | departamento nunca visto, con historial propio | todo | ridge: historial+clima | 0.46 | 0.48 | 0.021 (IC 95 %: -0.002 a 0.048) | no se distingue de cero |
| café | departamento nunca visto, con historial propio | todo | lgbm: historial+clima+ENSO | 0.56 | 0.57 | 0.004 (IC 95 %: -0.009 a 0.018) | no se distingue de cero |
| café | departamento nunca visto, sin historial | todo | ridge: ubicación+clima | 0.00 | 0.07 | 0.075 (IC 95 %: 0.029 a 0.125) | mejora |
| café | departamento nunca visto, sin historial | todo | lgbm: ubicación+clima+ENSO | -0.01 | 0.16 | 0.169 (IC 95 %: 0.110 a 0.246) | mejora |
| café | años futuros | sin 2019 (reentrenado) | ridge: historial+clima | 0.37 | 0.36 | -0.013 (IC 95 %: -0.086 a 0.050) | no se distingue de cero |
| café | años futuros | sin 2019 (reentrenado) | lgbm: historial+clima+ENSO | 0.36 | 0.32 | -0.042 (IC 95 %: -0.144 a 0.044) | no se distingue de cero |
| café | años futuros | sin años de ajuste uniforme (reentrenado) | ridge: historial+clima | 0.15 | 0.05 | -0.099 (IC 95 %: -0.289 a -0.020) | empeora |
| café | años futuros | sin años de ajuste uniforme (reentrenado) | lgbm: historial+clima+ENSO | 0.23 | 0.15 | -0.077 (IC 95 %: -0.200 a 0.102) | no se distingue de cero |
| cacao | años futuros | todo | ridge: historial+clima | 0.45 | 0.44 | -0.007 (IC 95 %: -0.017 a 0.002) | no se distingue de cero |
| cacao | años futuros | todo | lgbm: historial+clima+ENSO | 0.42 | 0.40 | -0.013 (IC 95 %: -0.045 a 0.018) | no se distingue de cero |
| cacao | años futuros | sin 2019 | ridge: historial+clima | 0.51 | 0.51 | -0.008 (IC 95 %: -0.018 a 0.001) | no se distingue de cero |
| cacao | años futuros | sin 2019 | lgbm: historial+clima+ENSO | 0.49 | 0.47 | -0.019 (IC 95 %: -0.051 a 0.012) | no se distingue de cero |
| cacao | años futuros | 2013-2018 | ridge: historial+clima | 0.59 | 0.59 | -0.002 (IC 95 %: -0.014 a 0.012) | no se distingue de cero |
| cacao | años futuros | 2013-2018 | lgbm: historial+clima+ENSO | 0.57 | 0.56 | -0.009 (IC 95 %: -0.033 a 0.024) | no se distingue de cero |
| cacao | años futuros | 2019-2025 | ridge: historial+clima | 0.34 | 0.33 | -0.011 (IC 95 %: -0.025 a 0.000) | empeora |
| cacao | años futuros | 2019-2025 | lgbm: historial+clima+ENSO | 0.30 | 0.29 | -0.016 (IC 95 %: -0.065 a 0.033) | no se distingue de cero |
| cacao | municipio nunca visto, con historial propio | todo | ridge: historial+clima | 0.46 | 0.46 | 0.002 (IC 95 %: -0.004 a 0.008) | no se distingue de cero |
| cacao | municipio nunca visto, con historial propio | todo | lgbm: historial+clima+ENSO | 0.45 | 0.49 | 0.039 (IC 95 %: 0.014 a 0.081) | mejora |
| cacao | municipio nunca visto, sin historial | todo | ridge: ubicación+clima | 0.03 | 0.03 | 0.004 (IC 95 %: -0.005 a 0.014) | no se distingue de cero |
| cacao | municipio nunca visto, sin historial | todo | lgbm: ubicación+clima+ENSO | 0.01 | 0.10 | 0.086 (IC 95 %: 0.055 a 0.122) | mejora |
| cacao | departamento nunca visto, con historial propio | todo | ridge: historial+clima | 0.46 | 0.46 | 0.000 (IC 95 %: -0.005 a 0.006) | no se distingue de cero |
| cacao | departamento nunca visto, con historial propio | todo | lgbm: historial+clima+ENSO | 0.44 | 0.46 | 0.027 (IC 95 %: 0.005 a 0.059) | mejora |
| cacao | departamento nunca visto, sin historial | todo | ridge: ubicación+clima | 0.02 | 0.01 | -0.005 (IC 95 %: -0.014 a 0.006) | no se distingue de cero |
| cacao | departamento nunca visto, sin historial | todo | lgbm: ubicación+clima+ENSO | -0.02 | 0.00 | 0.024 (IC 95 %: -0.001 a 0.050) | no se distingue de cero |
| cacao | años futuros | sin 2019 (reentrenado) | ridge: historial+clima | 0.52 | 0.52 | -0.004 (IC 95 %: -0.014 a 0.004) | no se distingue de cero |
| cacao | años futuros | sin 2019 (reentrenado) | lgbm: historial+clima+ENSO | 0.49 | 0.49 | -0.001 (IC 95 %: -0.018 a 0.019) | no se distingue de cero |

En los municipios nunca vistos, el modelo sí conoce otros municipios del mismo año. Por eso el clima puede ayudarle a reconocer si fue un año bueno o malo para el país, algo que no se sabe al predecir un año futuro.

**Placebo.** Mismo modelo con el clima de otros años: café, R² 0.275 con el clima real y 0.287 de mediana (de 0.232 a 0.362) con años barajados; el real supera a 12 de 30; cacao, R² 0.402 con el clima real y 0.414 de mediana (de 0.386 a 0.440) con años barajados; el real supera a 7 de 30.

**Panel: señal nacional o local.** Parte de la variación que explica el clima dentro de la muestra. Con efecto de año solo queda la diferencia entre municipios en un mismo año. Si el valor no supera al de años barajados, no hay señal:

| Cultivo | Efectos fijos | R² dentro | Barajado, mediana | Barajado, percentil 95 | p |
| --- | --- | --- | --- | --- | --- |
| café | municipio | 0.100 | 0.047 | 0.092 | 0.037 |
| café | municipio + año | 0.003 | 0.005 | 0.009 | 0.857 |
| cacao | municipio | 0.010 | 0.008 | 0.015 | 0.262 |
| cacao | municipio + año | 0.002 | 0.003 | 0.006 | 0.814 |

**Otros hiperparámetros.** Aporte del clima en años futuros:

| Cultivo | Modelo | Variante | R² sin | R² con | Cambio |
| --- | --- | --- | --- | --- | --- |
| café | ridge: historial+clima | menos regularizado | 0.33 | 0.31 | -0.023 (IC 95 %: -0.071 a 0.020) |
| café | lgbm: historial+clima+ENSO | más simple | 0.30 | 0.29 | -0.009 (IC 95 %: -0.076 a 0.058) |
| café | ridge: historial+clima | más regularizado | 0.33 | 0.32 | -0.011 (IC 95 %: -0.061 a 0.031) |
| café | lgbm: historial+clima+ENSO | más complejo | 0.31 | 0.26 | -0.052 (IC 95 %: -0.172 a 0.038) |
| cacao | ridge: historial+clima | menos regularizado | 0.45 | 0.44 | -0.008 (IC 95 %: -0.018 a 0.001) |
| cacao | lgbm: historial+clima+ENSO | más simple | 0.42 | 0.41 | -0.014 (IC 95 %: -0.045 a 0.013) |
| cacao | ridge: historial+clima | más regularizado | 0.44 | 0.44 | -0.004 (IC 95 %: -0.011 a 0.003) |
| cacao | lgbm: historial+clima+ENSO | más complejo | 0.39 | 0.38 | -0.009 (IC 95 %: -0.039 a 0.022) |

**Cuánto engaña la división aleatoria.** R² de LightGBM con solo clima al mezclar filas al azar, frente al de años futuros: café, 0.36 frente a -0.06; cacao, 0.16 frente a 0.04.

## 2. Otros datos abiertos

Cambio de R² en años futuros al añadir cada bloque, por separado, al historial. Son 34 comparaciones: por azar, alguna puede salir distinta de cero.

| Cultivo | Bloque | Modelo | Cambio | Lectura |
| --- | --- | --- | --- | --- |
| cacao | ENSO (ONI) | lgbm | -0.009 (IC 95 %: -0.039 a 0.020) | no se distingue de cero |
| cacao | ENSO (ONI) | ridge | 0.005 (IC 95 %: -0.004 a 0.016) | no se distingue de cero |
| cacao | aptitud UPRA | lgbm | 0.003 (IC 95 %: -0.004 a 0.010) | no se distingue de cero |
| cacao | aptitud UPRA | ridge | 0.001 (IC 95 %: -0.003 a 0.004) | no se distingue de cero |
| cacao | clima medio del sitio | lgbm | 0.001 (IC 95 %: -0.005 a 0.007) | no se distingue de cero |
| cacao | clima medio del sitio | ridge | 0.000 (IC 95 %: -0.002 a 0.002) | no se distingue de cero |
| cacao | coca | lgbm | 0.000 (IC 95 %: -0.004 a 0.005) | no se distingue de cero |
| cacao | coca | ridge | -0.001 (IC 95 %: -0.002 a 0.000) | no se distingue de cero |
| cacao | crédito FINAGRO | lgbm | 0.001 (IC 95 %: -0.005 a 0.007) | no se distingue de cero |
| cacao | crédito FINAGRO | ridge | -0.004 (IC 95 %: -0.020 a 0.000) | no se distingue de cero |
| cacao | lluvia CHIRPS | lgbm | 0.001 (IC 95 %: -0.012 a 0.012) | no se distingue de cero |
| cacao | lluvia CHIRPS | ridge | 0.002 (IC 95 %: -0.004 a 0.008) | no se distingue de cero |
| cacao | precios | lgbm | -0.004 (IC 95 %: -0.026 a 0.016) | no se distingue de cero |
| cacao | precios | ridge | -0.008 (IC 95 %: -0.026 a 0.004) | no se distingue de cero |
| cacao | suelos Agrosavia | lgbm | 0.005 (IC 95 %: -0.004 a 0.014) | no se distingue de cero |
| cacao | suelos Agrosavia | ridge | -0.002 (IC 95 %: -0.006 a 0.002) | no se distingue de cero |
| café | ENSO (ONI) | lgbm | -0.024 (IC 95 %: -0.135 a 0.065) | no se distingue de cero |
| café | ENSO (ONI) | ridge | 0.014 (IC 95 %: -0.055 a 0.091) | no se distingue de cero |
| café | aptitud UPRA | lgbm | -0.001 (IC 95 %: -0.008 a 0.005) | no se distingue de cero |
| café | aptitud UPRA | ridge | 0.000 (IC 95 %: -0.003 a 0.003) | no se distingue de cero |
| café | clima medio del sitio | lgbm | 0.000 (IC 95 %: -0.012 a 0.010) | no se distingue de cero |
| café | clima medio del sitio | ridge | 0.001 (IC 95 %: -0.007 a 0.009) | no se distingue de cero |
| café | coca | lgbm | -0.001 (IC 95 %: -0.013 a 0.007) | no se distingue de cero |
| café | coca | ridge | 0.000 (IC 95 %: -0.002 a 0.001) | no se distingue de cero |
| café | crédito FINAGRO | lgbm | 0.003 (IC 95 %: -0.005 a 0.011) | no se distingue de cero |
| café | crédito FINAGRO | ridge | -0.013 (IC 95 %: -0.079 a 0.002) | no se distingue de cero |
| café | lluvia CHIRPS | lgbm | -0.016 (IC 95 %: -0.048 a 0.011) | no se distingue de cero |
| café | lluvia CHIRPS | ridge | 0.005 (IC 95 %: -0.022 a 0.031) | no se distingue de cero |
| café | precios | lgbm | -0.023 (IC 95 %: -0.095 a 0.032) | no se distingue de cero |
| café | precios | ridge | -0.027 (IC 95 %: -0.110 a 0.054) | no se distingue de cero |
| café | suelos Agrosavia | lgbm | 0.002 (IC 95 %: -0.010 a 0.014) | no se distingue de cero |
| café | suelos Agrosavia | ridge | 0.000 (IC 95 %: -0.003 a 0.003) | no se distingue de cero |
| café | tecnificación del café | lgbm | 0.002 (IC 95 %: -0.015 a 0.016) | no se distingue de cero |
| café | tecnificación del café | ridge | 0.011 (IC 95 %: -0.028 a 0.054) | no se distingue de cero |

**Producción nacional de café.** Usa solo la producción de la Federación del año y los totales del año anterior, que se conocen antes de publicarse la EVA. Se evalúa desde 2014, primer año con las dos fuentes de acuerdo el año anterior. `regla` es repetir el rendimiento del año anterior.

| Años | Modelo | Bloque | R² sin | R² con | Cambio | Lectura |
| --- | --- | --- | --- | --- | --- | --- |
| sin 2019 | regla | + producción FNC anual | 0.35 | 0.43 | 0.087 (IC 95 %: 0.021 a 0.181) | mejora |
| sin 2019 | regla | + producción FNC enero-septiembre | 0.35 | 0.42 | 0.067 (IC 95 %: -0.011 a 0.168) | no se distingue de cero |
| 2014-2018 | regla | + producción FNC anual | 0.50 | 0.56 | 0.058 (IC 95 %: -0.026 a 0.339) | no se distingue de cero |
| 2014-2018 | regla | + producción FNC enero-septiembre | 0.50 | 0.54 | 0.045 (IC 95 %: -0.028 a 0.306) | no se distingue de cero |
| 2019-2025 | regla | + producción FNC anual | 0.15 | 0.24 | 0.091 (IC 95 %: 0.016 a 0.184) | mejora |
| 2019-2025 | regla | + producción FNC enero-septiembre | 0.15 | 0.22 | 0.071 (IC 95 %: -0.030 a 0.178) | no se distingue de cero |
| sin años de ajuste uniforme | regla | + producción FNC anual | 0.06 | 0.13 | 0.070 (IC 95 %: -0.002 a 0.213) | no se distingue de cero |
| sin años de ajuste uniforme | regla | + producción FNC enero-septiembre | 0.06 | 0.10 | 0.040 (IC 95 %: -0.041 a 0.185) | no se distingue de cero |
| todo 2014-2025 | regla | + producción FNC anual | 0.27 | 0.34 | 0.080 (IC 95 %: 0.014 a 0.172) | mejora |
| todo 2014-2025 | regla | + producción FNC enero-septiembre | 0.27 | 0.33 | 0.062 (IC 95 %: -0.014 a 0.159) | no se distingue de cero |
| sin 2019 | ridge | + producción FNC anual | 0.32 | 0.32 | 0.000 (IC 95 %: -0.023 a 0.018) | no se distingue de cero |
| sin 2019 | ridge | + producción FNC enero-septiembre | 0.32 | 0.32 | -0.002 (IC 95 %: -0.026 a 0.014) | no se distingue de cero |
| sin 2019 | ridge | + clima | 0.32 | 0.30 | -0.022 (IC 95 %: -0.081 a 0.031) | no se distingue de cero |
| sin 2019 | ridge | + producción FNC anual y clima | 0.32 | 0.29 | -0.036 (IC 95 %: -0.120 a 0.030) | no se distingue de cero |
| 2014-2018 | ridge | + producción FNC anual | 0.38 | 0.36 | -0.022 (IC 95 %: -0.081 a 0.001) | no se distingue de cero |
| 2014-2018 | ridge | + producción FNC enero-septiembre | 0.38 | 0.37 | -0.016 (IC 95 %: -0.061 a 0.005) | no se distingue de cero |
| 2014-2018 | ridge | + clima | 0.38 | 0.38 | -0.004 (IC 95 %: -0.025 a 0.043) | no se distingue de cero |
| 2014-2018 | ridge | + producción FNC anual y clima | 0.38 | 0.39 | 0.004 (IC 95 %: -0.033 a 0.097) | no se distingue de cero |
| 2019-2025 | ridge | + producción FNC anual | 0.25 | 0.27 | 0.011 (IC 95 %: -0.015 a 0.030) | no se distingue de cero |
| 2019-2025 | ridge | + producción FNC enero-septiembre | 0.25 | 0.26 | 0.005 (IC 95 %: -0.020 a 0.023) | no se distingue de cero |
| 2019-2025 | ridge | + clima | 0.25 | 0.22 | -0.032 (IC 95 %: -0.119 a 0.036) | no se distingue de cero |
| 2019-2025 | ridge | + producción FNC anual y clima | 0.25 | 0.20 | -0.051 (IC 95 %: -0.174 a 0.031) | no se distingue de cero |
| sin años de ajuste uniforme | ridge | + producción FNC anual | 0.18 | 0.18 | 0.002 (IC 95 %: -0.021 a 0.012) | no se distingue de cero |
| sin años de ajuste uniforme | ridge | + producción FNC enero-septiembre | 0.18 | 0.18 | 0.001 (IC 95 %: -0.027 a 0.017) | no se distingue de cero |
| sin años de ajuste uniforme | ridge | + clima | 0.18 | 0.15 | -0.027 (IC 95 %: -0.052 a 0.002) | no se distingue de cero |
| sin años de ajuste uniforme | ridge | + producción FNC anual y clima | 0.18 | 0.15 | -0.026 (IC 95 %: -0.070 a 0.024) | no se distingue de cero |
| todo 2014-2025 | ridge | + producción FNC anual | 0.30 | 0.30 | 0.000 (IC 95 %: -0.021 a 0.017) | no se distingue de cero |
| todo 2014-2025 | ridge | + producción FNC enero-septiembre | 0.30 | 0.30 | -0.001 (IC 95 %: -0.022 a 0.013) | no se distingue de cero |
| todo 2014-2025 | ridge | + clima | 0.30 | 0.28 | -0.023 (IC 95 %: -0.077 a 0.024) | no se distingue de cero |
| todo 2014-2025 | ridge | + producción FNC anual y clima | 0.30 | 0.26 | -0.033 (IC 95 %: -0.111 a 0.026) | no se distingue de cero |
| sin 2019 | lgbm | + producción FNC anual | 0.32 | 0.32 | -0.001 (IC 95 %: -0.104 a 0.087) | no se distingue de cero |
| sin 2019 | lgbm | + producción FNC enero-septiembre | 0.32 | 0.34 | 0.016 (IC 95 %: -0.110 a 0.114) | no se distingue de cero |
| sin 2019 | lgbm | + clima | 0.32 | 0.30 | -0.022 (IC 95 %: -0.074 a 0.029) | no se distingue de cero |
| sin 2019 | lgbm | + producción FNC anual y clima | 0.32 | 0.33 | 0.005 (IC 95 %: -0.068 a 0.077) | no se distingue de cero |
| 2014-2018 | lgbm | + producción FNC anual | 0.37 | 0.26 | -0.116 (IC 95 %: -0.264 a 0.104) | no se distingue de cero |
| 2014-2018 | lgbm | + producción FNC enero-septiembre | 0.37 | 0.25 | -0.121 (IC 95 %: -0.365 a 0.086) | no se distingue de cero |
| 2014-2018 | lgbm | + clima | 0.37 | 0.32 | -0.053 (IC 95 %: -0.142 a 0.053) | no se distingue de cero |
| 2014-2018 | lgbm | + producción FNC anual y clima | 0.37 | 0.35 | -0.016 (IC 95 %: -0.130 a 0.164) | no se distingue de cero |
| 2019-2025 | lgbm | + producción FNC anual | 0.22 | 0.28 | 0.057 (IC 95 %: -0.017 a 0.116) | no se distingue de cero |
| 2019-2025 | lgbm | + producción FNC enero-septiembre | 0.22 | 0.31 | 0.090 (IC 95 %: 0.028 a 0.150) | mejora |
| 2019-2025 | lgbm | + clima | 0.22 | 0.22 | 0.001 (IC 95 %: -0.050 a 0.056) | no se distingue de cero |
| 2019-2025 | lgbm | + producción FNC anual y clima | 0.22 | 0.24 | 0.022 (IC 95 %: -0.060 a 0.094) | no se distingue de cero |
| sin años de ajuste uniforme | lgbm | + producción FNC anual | 0.17 | 0.19 | 0.016 (IC 95 %: -0.079 a 0.114) | no se distingue de cero |
| sin años de ajuste uniforme | lgbm | + producción FNC enero-septiembre | 0.17 | 0.22 | 0.047 (IC 95 %: 0.002 a 0.100) | mejora |
| sin años de ajuste uniforme | lgbm | + clima | 0.17 | 0.19 | 0.014 (IC 95 %: -0.035 a 0.074) | no se distingue de cero |
| sin años de ajuste uniforme | lgbm | + producción FNC anual y clima | 0.17 | 0.21 | 0.032 (IC 95 %: -0.044 a 0.120) | no se distingue de cero |
| todo 2014-2025 | lgbm | + producción FNC anual | 0.27 | 0.27 | 0.002 (IC 95 %: -0.097 a 0.087) | no se distingue de cero |
| todo 2014-2025 | lgbm | + producción FNC enero-septiembre | 0.27 | 0.29 | 0.022 (IC 95 %: -0.099 a 0.118) | no se distingue de cero |
| todo 2014-2025 | lgbm | + clima | 0.27 | 0.26 | -0.016 (IC 95 %: -0.071 a 0.034) | no se distingue de cero |
| todo 2014-2025 | lgbm | + producción FNC anual y clima | 0.27 | 0.28 | 0.010 (IC 95 %: -0.058 a 0.080) | no se distingue de cero |

Desde 2013 el total de las EVA coincide casi exactamente con el de la Federación. Parte de esta mejora puede reflejar que las EVA se ajustan a esa cifra, y no una predicción de la cosecha de cada municipio.

## 3. Ubicación

Rendimiento relativo al promedio nacional de cada año, promediado por municipio. «Viejo» es 2007-2018 y «nuevo», 2019-2025. La prueba que se parece a decidir una siembra es viejo → nuevo. Las columnas de tercios dan el rendimiento relativo real de los municipios que el modelo puso en el tercio más bajo y en el más alto.

| Cultivo | Entrena → evalúa | Validación | Modelo | R² | Spearman | Tercio bajo | Tercio alto |
| --- | --- | --- | --- | --- | --- | --- | --- |
| café | todo → todo | municipio no visto | base: promedio nacional | 0.00 |  |  |  |
| café | todo → todo | municipio no visto | vecinos (10 más cercanos) | 0.45 | 0.67 (IC 95 %: 0.52 a 0.78) | 0.80 | 1.05 |
| café | todo → todo | municipio no visto | ridge: coordenadas y altitud | 0.19 | 0.45 (IC 95 %: 0.26 a 0.64) | 0.82 | 1.00 |
| café | todo → todo | municipio no visto | lgbm: coordenadas y altitud | 0.41 | 0.64 (IC 95 %: 0.48 a 0.76) | 0.80 | 1.04 |
| café | todo → todo | municipio no visto | lgbm: coordenadas, altitud, aptitud y clima medio | 0.41 | 0.64 (IC 95 %: 0.48 a 0.76) | 0.81 | 1.04 |
| café | todo → todo | departamento no visto | base: promedio nacional | -0.06 |  |  |  |
| café | todo → todo | departamento no visto | vecinos (10 más cercanos) | 0.04 | 0.39 (IC 95 %: 0.17 a 0.57) | 0.84 | 0.99 |
| café | todo → todo | departamento no visto | ridge: coordenadas y altitud | 0.02 | 0.36 (IC 95 %: 0.18 a 0.57) | 0.83 | 0.99 |
| café | todo → todo | departamento no visto | lgbm: coordenadas y altitud | 0.17 | 0.44 (IC 95 %: 0.24 a 0.62) | 0.83 | 0.99 |
| café | todo → todo | departamento no visto | lgbm: coordenadas, altitud, aptitud y clima medio | 0.17 | 0.47 (IC 95 %: 0.27 a 0.64) | 0.83 | 1.01 |
| café | nuevo → nuevo | municipio no visto | base: promedio nacional | 0.00 |  |  |  |
| café | nuevo → nuevo | municipio no visto | vecinos (10 más cercanos) | 0.11 | 0.37 (IC 95 %: 0.18 a 0.48) | 0.87 | 1.03 |
| café | nuevo → nuevo | municipio no visto | ridge: coordenadas y altitud | 0.06 | 0.25 (IC 95 %: 0.06 a 0.42) | 0.88 | 1.00 |
| café | nuevo → nuevo | municipio no visto | lgbm: coordenadas y altitud | 0.11 | 0.35 (IC 95 %: 0.17 a 0.47) | 0.87 | 1.04 |
| café | nuevo → nuevo | municipio no visto | lgbm: coordenadas, altitud, aptitud y clima medio | 0.10 | 0.36 (IC 95 %: 0.19 a 0.48) | 0.87 | 1.03 |
| café | nuevo → nuevo | departamento no visto | base: promedio nacional | -0.04 |  |  |  |
| café | nuevo → nuevo | departamento no visto | vecinos (10 más cercanos) | -0.11 | 0.14 (IC 95 %: -0.05 a 0.31) | 0.91 | 0.99 |
| café | nuevo → nuevo | departamento no visto | ridge: coordenadas y altitud | -0.06 | 0.10 (IC 95 %: -0.07 a 0.27) | 0.91 | 0.97 |
| café | nuevo → nuevo | departamento no visto | lgbm: coordenadas y altitud | -0.05 | 0.17 (IC 95 %: 0.00 a 0.32) | 0.90 | 0.98 |
| café | nuevo → nuevo | departamento no visto | lgbm: coordenadas, altitud, aptitud y clima medio | -0.04 | 0.20 (IC 95 %: 0.04 a 0.34) | 0.89 | 0.99 |
| café | viejo → nuevo | municipio no visto | base: promedio nacional | -0.04 |  |  |  |
| café | viejo → nuevo | municipio no visto | vecinos (10 más cercanos) | -0.09 | 0.36 (IC 95 %: 0.19 a 0.48) | 0.89 | 1.04 |
| café | viejo → nuevo | municipio no visto | ridge: coordenadas y altitud | -0.03 | 0.27 (IC 95 %: 0.12 a 0.45) | 0.87 | 1.01 |
| café | viejo → nuevo | municipio no visto | lgbm: coordenadas y altitud | -0.05 | 0.33 (IC 95 %: 0.15 a 0.45) | 0.88 | 1.01 |
| café | viejo → nuevo | municipio no visto | lgbm: coordenadas, altitud, aptitud y clima medio | -0.10 | 0.33 (IC 95 %: 0.15 a 0.45) | 0.88 | 1.02 |
| café | viejo → nuevo | departamento no visto | base: promedio nacional | -0.07 |  |  |  |
| café | viejo → nuevo | departamento no visto | vecinos (10 más cercanos) | -0.22 | 0.23 (IC 95 %: 0.02 a 0.39) | 0.90 | 1.01 |
| café | viejo → nuevo | departamento no visto | ridge: coordenadas y altitud | -0.16 | 0.19 (IC 95 %: 0.05 a 0.37) | 0.87 | 0.97 |
| café | viejo → nuevo | departamento no visto | lgbm: coordenadas y altitud | -0.09 | 0.25 (IC 95 %: 0.05 a 0.39) | 0.90 | 1.00 |
| café | viejo → nuevo | departamento no visto | lgbm: coordenadas, altitud, aptitud y clima medio | -0.06 | 0.29 (IC 95 %: 0.09 a 0.42) | 0.89 | 1.02 |
| café | viejo → nuevo | municipio ya conocido | el propio municipio antes | -0.25 | 0.38 (IC 95 %: 0.23 a 0.48) | 0.86 | 1.03 |
| cacao | todo → todo | municipio no visto | base: promedio nacional | 0.00 |  |  |  |
| cacao | todo → todo | municipio no visto | vecinos (10 más cercanos) | 0.15 | 0.39 (IC 95 %: 0.21 a 0.53) | 0.93 | 1.11 |
| cacao | todo → todo | municipio no visto | ridge: coordenadas y altitud | 0.07 | 0.28 (IC 95 %: 0.12 a 0.43) | 0.96 | 1.09 |
| cacao | todo → todo | municipio no visto | lgbm: coordenadas y altitud | 0.16 | 0.38 (IC 95 %: 0.22 a 0.52) | 0.94 | 1.11 |
| cacao | todo → todo | municipio no visto | lgbm: coordenadas, altitud, aptitud y clima medio | 0.18 | 0.43 (IC 95 %: 0.28 a 0.57) | 0.93 | 1.13 |
| cacao | todo → todo | departamento no visto | base: promedio nacional | -0.02 |  |  |  |
| cacao | todo → todo | departamento no visto | vecinos (10 más cercanos) | -0.03 | 0.21 (IC 95 %: 0.09 a 0.33) | 0.97 | 1.07 |
| cacao | todo → todo | departamento no visto | ridge: coordenadas y altitud | 0.02 | 0.22 (IC 95 %: 0.07 a 0.37) | 0.99 | 1.07 |
| cacao | todo → todo | departamento no visto | lgbm: coordenadas y altitud | 0.02 | 0.24 (IC 95 %: 0.13 a 0.38) | 0.97 | 1.08 |
| cacao | todo → todo | departamento no visto | lgbm: coordenadas, altitud, aptitud y clima medio | 0.11 | 0.36 (IC 95 %: 0.23 a 0.49) | 0.94 | 1.11 |
| cacao | nuevo → nuevo | municipio no visto | base: promedio nacional | 0.00 |  |  |  |
| cacao | nuevo → nuevo | municipio no visto | vecinos (10 más cercanos) | -0.01 | 0.16 (IC 95 %: 0.05 a 0.26) | 0.95 | 1.04 |
| cacao | nuevo → nuevo | municipio no visto | ridge: coordenadas y altitud | 0.01 | 0.14 (IC 95 %: 0.04 a 0.21) | 0.95 | 1.02 |
| cacao | nuevo → nuevo | municipio no visto | lgbm: coordenadas y altitud | -0.04 | 0.12 (IC 95 %: 0.00 a 0.24) | 0.95 | 1.01 |
| cacao | nuevo → nuevo | municipio no visto | lgbm: coordenadas, altitud, aptitud y clima medio | -0.06 | 0.13 (IC 95 %: 0.01 a 0.24) | 0.96 | 1.04 |
| cacao | nuevo → nuevo | departamento no visto | base: promedio nacional | -0.01 |  |  |  |
| cacao | nuevo → nuevo | departamento no visto | vecinos (10 más cercanos) | -0.04 | 0.10 (IC 95 %: 0.02 a 0.19) | 0.97 | 1.02 |
| cacao | nuevo → nuevo | departamento no visto | ridge: coordenadas y altitud | 0.01 | 0.11 (IC 95 %: 0.00 a 0.19) | 0.96 | 1.02 |
| cacao | nuevo → nuevo | departamento no visto | lgbm: coordenadas y altitud | -0.10 | 0.08 (IC 95 %: -0.02 a 0.18) | 0.98 | 1.00 |
| cacao | nuevo → nuevo | departamento no visto | lgbm: coordenadas, altitud, aptitud y clima medio | -0.04 | 0.17 (IC 95 %: 0.08 a 0.25) | 0.95 | 1.04 |
| cacao | viejo → nuevo | municipio no visto | base: promedio nacional | -0.11 |  |  |  |
| cacao | viejo → nuevo | municipio no visto | vecinos (10 más cercanos) | -0.41 | 0.11 (IC 95 %: -0.02 a 0.21) | 0.97 | 1.03 |
| cacao | viejo → nuevo | municipio no visto | ridge: coordenadas y altitud | -0.11 | 0.18 (IC 95 %: 0.09 a 0.24) | 0.94 | 1.03 |
| cacao | viejo → nuevo | municipio no visto | lgbm: coordenadas y altitud | -0.28 | 0.14 (IC 95 %: 0.02 a 0.25) | 0.95 | 1.03 |
| cacao | viejo → nuevo | municipio no visto | lgbm: coordenadas, altitud, aptitud y clima medio | -0.32 | 0.17 (IC 95 %: 0.04 a 0.27) | 0.94 | 1.04 |
| cacao | viejo → nuevo | departamento no visto | base: promedio nacional | -0.11 |  |  |  |
| cacao | viejo → nuevo | departamento no visto | vecinos (10 más cercanos) | -0.43 | 0.05 (IC 95 %: -0.05 a 0.16) | 0.97 | 1.02 |
| cacao | viejo → nuevo | departamento no visto | ridge: coordenadas y altitud | -0.14 | 0.17 (IC 95 %: 0.09 a 0.23) | 0.94 | 1.03 |
| cacao | viejo → nuevo | departamento no visto | lgbm: coordenadas y altitud | -0.27 | 0.13 (IC 95 %: 0.01 a 0.24) | 0.96 | 1.03 |
| cacao | viejo → nuevo | departamento no visto | lgbm: coordenadas, altitud, aptitud y clima medio | -0.20 | 0.20 (IC 95 %: 0.10 a 0.28) | 0.94 | 1.04 |
| cacao | viejo → nuevo | municipio ya conocido | el propio municipio antes | -1.24 | 0.16 (IC 95 %: 0.06 a 0.26) | 0.95 | 1.05 |

De los municipios señalados como altos con los vecinos, viejo → nuevo, acabaron en el tercio alto 55 % en café y 41 % en cacao; por azar sería 33 %.

La app muestra una clase de zona solo si el intervalo de Spearman de esa prueba queda sobre cero. La regla original exigía además R² mayor que cero y se cambió después de ver los resultados; el motivo está en DECISIONES.md.

## Límites

- Los rendimientos son estimaciones municipales reportadas, no mediciones en lotes.
- En 2019 cambió el sistema de reporte. No se puede separar un cambio real de uno de método, y eso afecta a la comparación viejo → nuevo.
- El clima es el de la cabecera municipal. NASA POWER usa celdas de unos 50 km, que en la montaña mezclan altitudes muy distintas. Que no aporte aquí no significa que el clima no afecte al cultivo.
- Se dispone de pocos años: 19 de rendimiento y 13 de prueba. El clima cambia casi igual en todo el país, así que la muestra efectiva es pequeña.
- El calendario de cosechas solo existe para los años recientes y se aplicó a todos.
- El rendimiento no dice nada de costos, calidad, precios ni acceso.

## Lo que no se pudo comprobar

- Por qué se repiten o se ajustan los valores: las fuentes no lo documentan.
- Si son errores las cifras de café de 2020 en 23 municipios: su rendimiento (mediana) es 0.22 veces el menor de los años anterior y siguiente. Se conservaron.
- La edad y la variedad de los cultivos, que influyen mucho en el rendimiento: no hay datos abiertos por municipio y año.
- El acierto dentro de un municipio: no hay datos por lote.
- El crédito FINAGRO empieza en 2020, así que su prueba usa muy pocos años.
