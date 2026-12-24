# Decisiones

Lo que hubo que elegir y por qué. Donde había duda, se tomó la opción más conservadora.

## Datos

- **Café sin conversión de unidades.** Una serie dice «verde» y la otra «pergamino», pero desde
  2013 el total de las EVA está entre 95 % y 105 % del de la Federación en café verde.
- **Registros multiplicados por ~10.** Se descarta un registro si supera entre 6 y 15 veces al
  mismo municipio en el año anterior y en el siguiente, y si al menos 5 municipios del
  departamento dan ese salto el mismo año. Solo ocurre en café, Cundinamarca 2008.
- **Posibles errores por un factor de 5.** En 2020, varios municipios cafeteros tienen cerca de un
  quinto de su rendimiento habitual. No se puede probar que sea un error: se conservan y se listan
  en `resultados/valores_atipicos.csv`.
- **Ajuste uniforme.** Un año se marca si al menos 30 % de los municipios cambia por el mismo factor
  (±1 %) y ese factor no es 1. Si el factor es 1, son copias y se cuentan aparte.
- **Calendario de cosechas.** Solo existe para 2023-2025. Su promedio se aplica a todos los años; los
  departamentos sin calendario usan el promedio nacional.
- **Coordenadas.** El clima y la altitud son los de la cabecera municipal, no los de los lotes.

## Modelos

- **Mismas filas para todos.** Solo se evalúan registros con dato el año anterior.
- **Hiperparámetros** fijados y guardados en Git antes de la primera corrida.
- **Panel con 9 variables** (lluvia, temperatura y radiación en tres fases). Las 21 serían
  redundantes con tan pocos años.
- **Placebo:** se barajan años completos, iguales para todos los municipios. Así se conserva la
  estructura espacial del clima y solo se rompe su relación con el año.
- **Producción nacional.** Se usa la producción de la Federación del año y el total EVA del año
  anterior. Para entrenar con años anteriores a 2014, cuando las fuentes no coinciden en nivel, se
  usa el cambio anual de la propia Federación.
- **Intervalos de la ubicación:** remuestrean departamentos, porque los municipios vecinos se
  parecen entre sí.

## App

- **La regla para mostrar una zona cambió después de ver resultados.** La original, guardada en el
  primer commit, exigía orden (intervalo de Spearman sobre cero) y nivel (R² mayor que cero) al
  entrenar con 2007-2018 y evaluar en 2019-2025. El café cumple lo primero y no lo segundo. Como
  la app solo clasifica en bajo, medio y alto, ahora exige solo el orden, y advierte que las
  toneladas describen lo observado y no predicen una cosecha. Con la regla original no se
  mostraría ninguna clase, ni en café ni en cacao.
- **Municipio de unas coordenadas:** el de la cabecera más cercana, porque la app no lleva los
  límites municipales. Cerca de un límite puede ser otro, y la app lo dice.
- **Rango esperable:** del percentil 10 al 90 de los diez municipios vecinos.
- **Contorno simplificado:** se aceptan puntos a menos de 10 km de una cabecera aunque caigan
  fuera del contorno.

## Actualización mensual

- **Año final según los datos.** Es el último año de las EVA con al menos 80 % de los registros del
  año anterior. Un año a medio publicar se ignora hasta que se complete.
- **Clima solo hasta ese año.** El clima posterior no se usa: aún no hay rendimiento que explicar.
- **Archivos recortados.** Si una versión nueva pesa menos del 70 % de la anterior, se descarta y se
  conserva la copia que había.
- **2007-2018 y el corte de 2019 son fijos**, porque marcan el cambio de sistema de reporte. El
  periodo nuevo crece con cada año publicado.

## Docker

- Al esquema pedido se le añadió un volumen, `RESULTADOS.md`, para que el informe que escribe el
  contenedor quede en la raíz del proyecto.
- `requirements.txt` incluye además `pytest`, para correr las pruebas en la misma imagen.
  `matplotlib` y `statsmodels` están fijadas como se pidió, aunque el código no las importa.
