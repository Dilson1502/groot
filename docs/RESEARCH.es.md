# Qué pueden decir los datos abiertos sobre el rendimiento del café y el cacao en Colombia

*También en [inglés](RESEARCH.md).*

## Resumen

Quien siembra café o cacao en Colombia decide para muchos años, con datos
públicos que están repartidos en muchos portales. Este trabajo reúne
21.279 rendimientos anuales de municipios, entre 2007 y
2025, con datos de clima, suelos, aptitud, precios, crédito y producción
nacional, y prueba qué pueden predecir. Las pruebas usan años y lugares que los
modelos no habían visto, y comparan cada modelo con reglas simples, como repetir
el año anterior. Sobre el clima, no se pudo demostrar una mejora en años futuros, ni en café ni en cacao, con ninguno de los dos modelos. Sobre la ubicación,
en café, los diez municipios más cercanos ordenan las zonas, pero no aciertan su nivel; en cacao, no se pudo demostrar que los diez municipios más cercanos ordenen las zonas. Los próximos años solo se pueden predecir como un rango, que se
muestra junto con las veces que acertó en años pasados. La auditoría de los
rendimientos encuentra muchos valores copiados o ajustados, y eso limita a
cualquier modelo. Una aplicación web muestra la historia, los rangos y su
confiabilidad para cada municipio.

## Sobre este documento

Cuenta todo el camino, desde los datos públicos hasta la aplicación web: de
dónde sale cada conjunto de datos, cómo se limpió, qué se decidió y por qué, qué
algoritmos se usaron, cómo se probaron, qué no pueden decir y qué podría seguir.
No hace falta saber de estadística ni conocer el código. Los términos se
explican al final.

El mismo programa que hace el análisis escribe este documento, su versión en
inglés y [RESULTS.md](RESULTS.md), así que todos los resultados salen de las
mismas tablas. Las tablas completas están en `results/`, y la lista corta de
decisiones, en [DECISIONS.md](DECISIONS.md). Esos otros documentos y las tablas
están en inglés.

Las organizaciones que se nombran aquí publicaron los datos. No participaron en
este trabajo ni avalan sus conclusiones.

## Hallazgos principales

- **Qué se estudió:** el rendimiento del café y el cacao, en toneladas por
  hectárea, de los municipios de Colombia entre 2007 y 2025.
  Después de la limpieza quedan 21.279 registros: 11.614 de
  café y 9.665 de cacao.
- **Qué se preguntó:** cuánto aporta el clima a una predicción, qué otros datos
  abiertos ayudan, si la ubicación sirve para elegir dónde sembrar y entre qué
  límites pueden quedar los rendimientos de los próximos años.
- **Cómo se probó:** con años o lugares que el modelo no había visto, frente a
  reglas simples y con intervalos. Un efecto solo cuenta cuando su intervalo del
  95% no incluye el cero.
- **Clima:** no se pudo demostrar una mejora en años futuros, ni en café ni en cacao, con ninguno de los dos modelos.
- **Otros datos:** bloques que mejoran la predicción de años futuros con ambos modelos: en café, ninguno; en cacao, ninguno. Corregir el rendimiento del café del año anterior con la producción nacional de la Federación cambia el R² en 0,080 (IC del 95%: 0,014 a 0,172).
- **Ubicación:** en café, los diez municipios más cercanos ordenan las zonas, pero no aciertan su nivel; en cacao, no se pudo demostrar que los diez municipios más cercanos ordenen las zonas.
- **Predicción:** Los años hacia adelante que se pueden mostrar, con el porcentaje de rendimientos que sus rangos contuvieron: 2 en café (entre 80% y 81%); 4 en cacao (entre 78% y 83%).
- **Dos municipios:** está demostrado que la predicción los ordena mejor que
  adivinar en: café a 1 año, café a 2 años, cacao a 1 año, cacao a 2 años, cacao a 3 años, cacao a 4 años. Frente a elegir el de mayor último
  rendimiento conocido, no se ha demostrado que el modelo elija mejor. Sus puntajes dicen cuánto separa el pasado a dos municipios, no que el modelo aporte algo más.
- **El límite principal son los datos.** Muchos rendimientos municipales repiten
  el año anterior o cambian por el mismo factor en todo el país. La sección 4 lo
  mide.

## 1. Contexto y preguntas

El café y el cacao son cultivos permanentes: un lote tarda años en recuperar la
inversión, así que equivocarse de lugar sale caro. El país publica datos útiles
sobre ellos, pero cada conjunto tiene su propio portal, formato y códigos, y es
difícil saber cuánto ayuda cada uno a predecir un rendimiento. También es fácil
prometer demasiado: un modelo puede parecer preciso solo porque se probó con
datos que ya conocía.

Este trabajo une las fuentes y pregunta:

1. Si se conocen los rendimientos pasados de un municipio, ¿el clima mejora la
   predicción de un año futuro?
2. ¿La mejoran los suelos, la aptitud, los precios, el crédito, la tecnología o
   la producción nacional?
3. Si no se conocen los rendimientos pasados de un lugar, ¿sus vecinos o su
   ubicación dicen si es una buena zona?
4. ¿Se pueden predecir los próximos años, y cada cuánto acierta esa predicción?
5. Entre dos municipios, ¿la predicción puede decir cuál rendirá más?

La unidad de estudio es un cultivo en un municipio en un año. Nada de lo que hay
aquí describe una finca o un lote.

## 2. Fuentes

| Datos | Quién los publica | Qué dan | Conjunto |
| --- | --- | --- | --- |
| EVA 2007-2018 | Ministerio de Agricultura | Área sembrada y cosechada, y producción, por municipio y año | `2pnw-mmge` |
| EVA desde 2019 | UPRA | Lo mismo, con el nuevo sistema de reporte | `uejq-wxrr` |
| Calendario de cosechas | UPRA | Parte de la cosecha en cada mes, por departamento | `6nv9-uruw` |
| Aptitud para café y para cacao | UPRA | Hectáreas de cada clase, por municipio | `kwvf-nwea`, `jdjx-qer4` |
| DIVIPOLA | DANE | Códigos, nombres y coordenadas de las cabeceras municipales | `gdxc-w37w` |
| Análisis de suelos | AGROSAVIA | Resultados de laboratorio: pH, materia orgánica y nutrientes | `ch4u-f3i5` |
| Crédito agropecuario | FINAGRO | Crédito desembolsado para cada cultivo, desde 2020 | `jjvv-55ck` |
| Estadísticas cafeteras | Federación Nacional de Cafeteros (FNC) | Producción nacional mensual, precio interno, y área por departamento y tecnología | [Página](https://federaciondecafeteros.org/wp/estadisticas-cafeteras/) |
| Precios mundiales | Banco Mundial | Precios mensuales del café arábica y del cacao | [Página](https://www.worldbank.org/en/research/commodity-markets) |
| POWER | NASA | Clima mensual en cada cabecera municipal, en celdas de unos 50 km | [API](https://power.larc.nasa.gov/docs/services/api/) |
| CHIRPS v3 | Climate Hazards Center | Lluvia mensual, en celdas de unos 5 km | [Imágenes](https://data.chc.ucsb.edu/products/CHIRPS/v3.0/) |
| ONI | NOAA | Índice de El Niño y La Niña | [Archivo](https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt) |
| SRTM | OpenTopoData | Altitud de cada cabecera municipal | [API](https://www.opentopodata.org/) |
| Contorno de Colombia | Natural Earth | Borde para el mapa; los modelos no lo usan | [Página](https://www.naturalearthdata.com/) |

Los códigos de la última columna son conjuntos de
[datos.gov.co](https://www.datos.gov.co). Para abrir uno, escribe
`https://www.datos.gov.co/d/` seguido de su código.

NASA POWER da siete variables: lluvia, temperatura media, máxima y mínima,
humedad relativa, radiación solar y humedad del suelo en la zona de las raíces.

## 3. Cómo se obtuvieron los datos

- **Con un programa, nunca a mano.** Cada fuente tiene su propia clase, con su
  dirección y su consulta. La primera ejecución descarga unos 2 GB.
- **Solo lo necesario.** El portal filtra los dos cultivos y suma las áreas de
  aptitud, así que no se descargan los polígonos, que son pesados.
- **Se revisa cada respuesta.** Se rechaza una página de error o un archivo de
  otro tipo. Cada solicitud se intenta hasta cinco veces, con esperas cada vez
  más largas.
- **Se conserva la copia anterior** cuando una fuente falla o llega con menos
  del 70% de su tamaño anterior, y el informe lo dice.
- **El último año sale de los datos.** Es el último año de las EVA con al menos
  el 80% de los registros del año anterior. El clima solo se descarga hasta ese
  año.
- **Fuentes que faltan.** El análisis se detiene sin los rendimientos, el clima
  de la NASA o las coordenadas. Puede seguir sin suelos, crédito, precios
  mundiales o CHIRPS, y el informe nombra las que faltan.

En la última ejecución, todas las fuentes se descargaron sin problemas.

## 4. Limpieza y calidad de los rendimientos

### Unión de las dos series

Las EVA tienen dos series con columnas distintas. Se unieron así:

1. Las columnas reciben nombres comunes, y el café y el cacao, un solo nombre
   cada uno.
2. La serie antigua pierde el primer cero de algunos códigos municipales. Todos
   los códigos se completan a cinco dígitos, porque el código es lo que une
   todas las fuentes.
3. Las áreas y la producción se convierten en números. Lo que no es un número
   queda sin dato.
4. Un municipio solo puede aparecer una vez por cultivo y año. Si uno se repite,
   el programa se detiene en vez de elegir.
5. El rendimiento se vuelve a calcular como la producción dividida por el área
   cosechada. El rendimiento publicado no se usa.

### Unidades del café

La serie antigua dice «café verde» y la nueva, «pergamino», que tendría otro
peso. Los totales se compararon con los de la Federación, en café verde. Desde
2013, las EVA dan entre 0,95 y 1,05 veces esa cifra,
antes y después del cambio de nombre. No se aplicó ninguna conversión, porque
habría creado un salto falso. En 2007-2012, las EVA daban entre
1,09 y 1,51 veces esa cifra, así que esos años
tienen otro nivel.

### Registros descartados

Se leyeron 21.822 registros y se descartaron 543, el
2,5%. Cuenta la primera razón que se cumple:

| Razón | Café | Cacao |
| --- | --- | --- |
| Sin área cosechada | 91 | 410 |
| Sin producción | 4 | 25 |
| Departamento y año con rendimientos multiplicados por ~10 | 13 | 0 |
| Rendimiento mayor de 3 t/ha | 0 | 0 |

- **Rendimientos multiplicados por cerca de 10.** Un registro solo se descarta
  cuando es de 6 a 15 veces el rendimiento del mismo municipio tanto en el año
  anterior como en el siguiente, y al menos cinco municipios del departamento
  saltan a la vez. Un salto aislado puede ser real, así que se conserva. Se
  encontró en: café, departamento 25, 2008 (13 registros).
- **Máximo.** Se descartarían los registros de más de 3 t/ha.
  Registros descartados solo por este límite: 0.
- No se rellenó ni se suavizó nada. Un registro descartado es un año sin datos.

### Problemas que se conservaron y se midieron

No se puede probar que estos registros estén mal, así que se conservan, pero
limitan lo que cualquiera puede aprender de los datos:

- **Valores repetidos.** En promedio, cada año el 11% de los
  municipios con café y el 48% de los que tienen cacao reportan el
  mismo rendimiento del año anterior. El año más alto fue 2024 en cacao, con 86%. Un
  valor copiado hace que «será igual al año pasado» parezca una buena
  predicción.
- **Ajustes uniformes.** En algunos años, al menos el 30% de los municipios
  cambia por el mismo factor (±1%): en café, 2014, 2016, 2018, 2020, 2024; en cacao, ninguno. Eso parece una corrección
  aplicada a todos, no la cosecha de cada lugar. El análisis se repite sin esos
  años.
- **Cambio de sistema en 2019.** La correlación con el año anterior cae a
  0,18 en café y a 0,03 en cacao,
  mientras que en los demás años promedia 0,65 y
  0,70. No se puede separar un cambio real de un cambio de
  método, así que la página y las pruebas tratan los dos periodos por separado.
- **Valores muy bajos.** 40 registros están por debajo del 30% del menor
  de los años de alrededor. Están en `results/outliers.csv`.

`results/audit_by_year.csv` tiene estas medidas para cada cultivo y año.

### Limpieza de las otras fuentes

- **NASA POWER:** el código -999 pasa a ser un dato faltante, se quita el
  promedio anual que viene como mes 13, y la lluvia pasa de mm por día a mm por
  mes.
- **CHIRPS:** el valor es el de la celda que contiene la cabecera municipal. Los
  valores negativos pasan a ser datos faltantes.
- **Calendario de cosechas:** solo existe para 2023-2025. Su promedio se usa
  para todos los años, y los departamentos sin calendario usan el promedio
  nacional.
- **Suelos:** un resultado por debajo del límite de detección, como «<3.87»,
  cuenta como la mitad del límite. Un pH fuera de 3 a 10 pasa a ser un dato
  faltante. Cada municipio recibe la mediana de sus muestras solo cuando tiene
  al menos cinco. Se emparejan por nombre, sin tildes ni mayúsculas, porque esa
  fuente no tiene códigos.
- **Aptitud:** las hectáreas se convierten en el porcentaje del área en cada
  clase.
- **Federación de Cafeteros:** los miles de sacos de 60 kg se convierten en
  toneladas. Los nombres de sus departamentos se emparejan con los oficiales.

## 5. De los datos a las variables

Cada fila describe un municipio en un año solo con lo que se sabía antes de su
cosecha. La excepción es el clima del mismo año, que se les dio a los modelos a
propósito: si ni siquiera el clima real ayuda, es poco probable que ayude un
pronóstico del clima.

- **Historia:** los rendimientos de los últimos tres años, su promedio, el
  promedio y la dispersión de todos los años anteriores, cuántos son, el área
  del año anterior, y las coordenadas y la altitud.
- **Clima por fase:** los meses antes de la cosecha se agrupan en floración,
  llenado y cosecha. En café son de 8 a 10, de 2 a 7 y de 0 a 1 meses antes; en
  cacao, de 5 a 7, de 1 a 4 y el mismo mes. El calendario de cosechas del
  departamento da el peso de cada mes.
- **Anomalías:** cada variable del clima se compara con el promedio y la
  desviación del mismo mes y lugar en 1991-2006. Esos años son anteriores a los
  rendimientos, así que no revelan nada sobre ellos.
- **El Niño y La Niña:** el ONI, agrupado en las mismas fases.
- **Datos que cambian cada año,** como el crédito, los precios y la
  tecnología: entran con el valor del año anterior.
- **Filas:** solo municipios con rendimiento en el año anterior. Todos los
  modelos se comparan con las mismas filas, 19.810 entre los dos cultivos.

## 6. Algoritmos

| Algoritmo | Qué hace | Por qué está aquí |
| --- | --- | --- |
| Año anterior, promedio histórico | Repiten un valor conocido | Un modelo que no los supera no vale la pena |
| Regresión ridge | Suma las variables con pesos moderados | Es simple, y estable con variables parecidas entre sí |
| LightGBM | Une muchos árboles de decisión pequeños; cada uno corrige a los anteriores | Encuentra curvas y combinaciones que una suma no puede |
| Panel con efectos fijos | Compara cada municipio consigo mismo | Separa el efecto del clima del efecto del lugar |
| Diez municipios más cercanos | Promedia los vecinos | Funciona en lugares sin datos y es fácil de explicar |
| LightGBM de cuantiles con corrección conforme | Predice límites en vez de un solo valor | Da los rangos de la predicción |

Los hiperparámetros se fijaron y se guardaron en Git antes de la primera
ejecución, y no se ajustaron después. LightGBM tiene 300 árboles de 15
hojas, con al menos 40 registros en cada hoja y una tasa de aprendizaje
de 0,03. Ridge tiene una penalización de 10. Una variante más simple
y una más compleja de cada uno comprueban que las conclusiones no dependen de
esa elección. La semilla es fija y no se guarda ningún modelo. El apéndice tiene
las variables, los años, las combinaciones y el número de modelos de cada
experimento.

### Cómo se calculan los límites de la predicción

1. Cinco modelos LightGBM aprenden los cuantiles 10, 25, 50, 75 y 90 del
   rendimiento a partir de la historia.
2. Predicen años pasados como si todavía no hubieran ocurrido.
3. La distancia entre esos límites y lo que de verdad pasó dice cuánto hay que
   ampliarlos o estrecharlos. Esto se llama regresión cuantílica conforme.
4. El resultado es un rango amplio que debería contener el 80% de los
   rendimientos, uno estrecho para el 50% y un valor central.

Cada número de años hacia adelante tiene sus propios modelos, entrenados con lo
que se sabía esa cantidad de años antes. Ninguna predicción se usa para hacer
otra.

## 7. Cómo se probó

- **Años futuros.** Para predecir un año, el modelo solo se entrena con los años
  anteriores. Los años probados son 2013-2025. Esta es la
  prueba principal, porque es la situación real de quien decide.
- **Lugares no vistos.** Se dejan por fuera municipios o departamentos enteros,
  con su propia historia y sin ella.
- **División al azar, como advertencia.** Mezclar todas las filas le permite al
  modelo ver otros municipios del mismo año. R² de LightGBM solo con clima:
  en café, 0,36 con la división al azar y -0,06 en años futuros; en cacao, 0,16 con la división al azar y 0,04 en años futuros. Un estudio que solo reporte la división al azar prometería
  mucho más de lo que puede dar.
- **Placebo.** El mismo modelo recibe el clima de otros años. Si el clima real
  no le gana al barajado, no aporta información.
- **Intervalos.** Salen de 2.000 repeticiones que vuelven a sortear años y
  municipios. Los registros de un mismo año no son independientes, e ignorarlo
  daría intervalos demasiado estrechos. Para la ubicación se sortean
  departamentos enteros.
- **Años dudosos.** Las pruebas se repiten sin 2019 y sin los años con un ajuste
  uniforme.

El R² dice qué parte de las diferencias se predice: 1 es perfecto, 0 equivale a
dar siempre el promedio, y puede ser negativo.

## 8. Resultados

### Clima

Nada que se pueda demostrar al predecir años futuros. Cambio en R² al agregar el clima a la historia del municipio: café, -0,022 (IC del 95%: -0,071 a 0,021) con ridge y -0,032 (IC del 95%: -0,126 a 0,046) con LightGBM; cacao, -0,007 (IC del 95%: -0,017 a 0,002) con ridge y -0,013 (IC del 95%: -0,045 a 0,018) con LightGBM.

**Placebo.** El mismo modelo con el clima de otros años: café, R² de 0,275 con el clima real y una mediana de 0,287 (0,232 a 0,362) con los años barajados; el real supera a 12 de 30; cacao, R² de 0,402 con el clima real y una mediana de 0,414 (0,386 a 0,440) con los años barajados; el real supera a 7 de 30.

Esto no significa que el clima no afecte al cultivo. Significa que, con el clima
de la cabecera municipal y rendimientos reportados por municipio, no mejora la
predicción de un año futuro de una forma que se pueda demostrar. Cuando se deja
por fuera un lugar pero se conoce su año, el clima puede ayudar más, porque dice
si ese año fue bueno o malo. Esas pruebas están en [RESULTS.md](RESULTS.md).

### Otros datos abiertos

Bloques que mejoran la predicción de años futuros con ambos modelos: en café, ninguno; en cacao, ninguno. En café, corregir el valor del año anterior con la producción nacional que publica la Federación cambia el R² de 0,27 a 0,34: 0,080 (IC del 95%: 0,014 a 0,172). Esa corrección ajusta el nivel del país en ese año, no distingue entre municipios, y parte de ella puede deberse a que las EVA se ajustan a esa cifra. Agregada a los modelos, no hay una mejora demostrable: ridge 0,000 (IC del 95%: -0,021 a 0,017); LightGBM 0,002 (IC del 95%: -0,097 a 0,087).

### Ubicación

Prueba: decidir con los datos de 2007-2018 de los diez municipios vecinos y mirar qué pasó en 2019-2025. En café, solo como orientación general: los vecinos ordenan las zonas, pero no aciertan el nivel. Correlación de orden de 0,36 (IC del 95%: 0,19 a 0,48) y R² de -0,09; los municipios marcados como altos rindieron 1,04 veces el promedio nacional y los marcados como bajos, 0,89. En cacao, los vecinos no ayudan a elegir. Correlación de orden de 0,11 (IC del 95%: -0,02 a 0,21) y R² de -0,41; los municipios marcados como altos rindieron 1,03 veces el promedio nacional y los marcados como bajos, 0,97. El mejor de los otros modelos (ridge: coordenadas y altitud) apenas ordena: 0,18 (IC del 95%: 0,09 a 0,24), con 1,03 frente a 0,94. Es una señal débil, escogida entre varios modelos, y no alcanza para elegir un sitio.

### Predicción de los próximos años

Solo como un rango. Prueba: predecir cada año con los anteriores y dar un rango que debería contener el 80% de los rendimientos. En café, contuvo el 80% de los rendimientos, y el 39% en el peor año (2017); no se ha demostrado que el valor central sea mejor que repetir el año anterior (cambio en R² de -0,041 (IC del 95%: -0,174 a 0,158)). En cacao, contuvo el 79% de los rendimientos, y el 47% en el peor año (2019); no se ha demostrado que el valor central sea mejor que repetir el año anterior (cambio en R² de 0,045 (IC del 95%: -0,016 a 0,123)). Los años hacia adelante que se pueden mostrar, con el porcentaje de rendimientos que sus rangos contuvieron: 2 en café (entre 80% y 81%); 4 en cacao (entre 78% y 83%). Entre dos municipios, elegir el de mayor valor central para el año siguiente obtiene este puntaje, donde adivinar da 50 y acertar siempre da 100: 66 en café (sirve para nombrar un favorito); 60 en cacao (sirve para nombrar un favorito).

Los años que se prueban de la misma manera, y cuáles de ellos muestra la
aplicación:

| Cultivo | Años hacia adelante | Años probados | % en el rango amplio | Peor año | Ancho medio, t/ha | Pérdida pinball | Pérdida, último rendimiento | Pérdida, país | Cumple la regla | Se muestra |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| café | 1 | 10 | 80 | 39 (2017) | 0,68 | 0,0761 | 0,0731 | 0,0988 | no | sí |
| café | 2 | 8 | 81 | 59 (2018) | 0,86 | 0,0952 | 0,1092 | 0,1028 | sí | sí |
| café | 3 | 6 | 85 | 77 (2025) | 0,99 | 0,1027 | 0,1397 | 0,0980 | no | no |
| café | 4 | 4 | 84 | 80 (2023) | 1,11 | 0,1103 | 0,1660 | 0,1048 | no | no |
| café | 5 | 2 | 90 | 89 (2025) | 1,31 | 0,1091 | 0,1547 | 0,1249 | no | no |
| cacao | 1 | 10 | 79 | 47 (2019) | 0,27 | 0,0326 | 0,0338 | 0,0507 | sí | sí |
| cacao | 2 | 8 | 78 | 57 (2020) | 0,40 | 0,0451 | 0,0497 | 0,0514 | sí | sí |
| cacao | 3 | 6 | 80 | 66 (2020) | 0,47 | 0,0511 | 0,0578 | 0,0528 | sí | sí |
| cacao | 4 | 4 | 83 | 76 (2022) | 0,50 | 0,0539 | 0,0622 | 0,0556 | sí | sí |
| cacao | 5 | 2 | 83 | 83 (2025) | 0,52 | 0,0579 | 0,0690 | 0,0594 | no | no |

El rango se amplía con los años: así conserva su porcentaje de aciertos. Ese
porcentaje es un promedio. En un año malo para todo el país, muchos municipios
se salen de su rango a la vez, y por eso siempre se da también el peor año.

Un año se muestra cuando tiene al menos 4 años probados, su
rango contuvo al menos el 75% de los rendimientos y es mejor que dos
rangos simples: el último rendimiento con sus errores pasados, y los
rendimientos de todo el país. El año siguiente se muestra siempre, por decisión
del dueño del proyecto. Solo tienen predicción los municipios con rendimiento en
el último año.

### Cuál de dos municipios rendiría más

Los rangos de dos municipios casi siempre se cruzan. Eso solo no dice cuál
rendirá más, porque un año malo afecta a muchos municipios a la vez. Por eso la
pregunta se probó directamente con años pasados:

1. Cada dos municipios del mismo cultivo y año probado son una pareja. El
   favorito es el de mayor valor central.
2. Una pareja vale 100 cuando el favorito rindió más, 50 cuando empataron y 0 en
   los demás casos. Adivinar da 50.
3. La cuenta principal deja por fuera las parejas con un rendimiento copiado del
   año anterior o ajustado como el resto del país, porque esas cifras conservan
   el orden viejo sin medirlo. Una segunda cuenta tiene todas las parejas.
4. La regla simple con la que se compara elige el municipio con el mayor último
   rendimiento conocido.

Las preguntas y las reglas se guardaron en Git antes de contar cualquier pareja.
En la cuenta principal:

| Cultivo | Años hacia adelante | Años probados | Puntaje de la predicción | Puntaje de la regla simple | Se nombra favorito |
| --- | --- | --- | --- | --- | --- |
| café | 1 | 10 | 66,1 (IC del 95%: 62,8 a 70,0) | 67,5 | sí |
| café | 2 | 8 | 62,8 (IC del 95%: 60,4 a 65,0) | 63,0 | sí |
| cacao | 1 | 10 | 60,5 (IC del 95%: 54,6 a 69,6) | 60,7 | sí |
| cacao | 2 | 8 | 55,2 (IC del 95%: 51,8 a 61,3) | 55,8 | sí |
| cacao | 3 | 6 | 55,8 (IC del 95%: 52,7 a 59,9) | 54,8 | sí |
| cacao | 4 | 4 | 56,7 (IC del 95%: 52,8 a 61,4) | 57,9 | sí |

Frente a la regla simple, no se ha demostrado que el modelo elija mejor. Sus puntajes dicen cuánto separa el pasado a dos municipios, no que el modelo aporte algo más.

- Está demostrado que la predicción es mejor en la cuenta principal:
  ninguno.
- Está demostrado que la regla simple es mejor en la cuenta principal:
  ninguno.
- Está demostrado que la regla simple es mejor con todas las parejas:
  café a 1 año, cacao a 1 año, cacao a 2 años.

Se nombra un favorito cuando está demostrado que su puntaje supera 50 en las dos
cuentas y no está demostrado que la regla simple sea mejor en la principal. Es
claro cuando ganó al menos el 70% de las parejas con una diferencia
parecida, leve desde el 60% y, en los demás casos, los dos están casi
empatados.

Los límites de los rangos se prueban de una forma parecida. Se dice que el
municipio con el límite inferior más alto tiene menos riesgo, y que el del
límite superior más alto tiene más potencial, solo donde los años pasados lo
demuestran. El menor riesgo no está demostrado para: cacao a 4 años. El mayor
potencial no está demostrado para: café a 2 años.

Las parejas comparten años y municipios, así que hay mucha menos evidencia de la
que sugiere su número. Con pocos años probados, los intervalos de los plazos más
largos son demasiado estrechos. Las tablas por tamaño de la diferencia están en
[RESULTS.md](RESULTS.md).

## 9. Decisiones tomadas después de ver resultados

Una prueba vale tanto como las reglas que se fijaron antes de hacerla. Estas
cambiaron después:

- **Zonas de la página.** La primera regla les pedía a los vecinos acertar tanto
  el orden como el nivel de los rendimientos. El café acierta el orden y no el
  nivel. Ahora la página solo pide el orden. Dice bajo, medio o alto, y advierte
  que las toneladas de la zona describen el pasado.
- **Predicción del año siguiente.** Con el primer método y la primera regla no
  se podía mostrar ninguno de los dos cultivos. Entonces se compararon tres
  métodos, con un criterio escrito antes de entrenarlos. El dueño del proyecto
  decidió mostrar la predicción junto con su porcentaje real de aciertos.
- **Elegir entre tres métodos** con los mismos años hace que el elegido parezca
  un poco mejor de lo que es.
- **Varios años hacia adelante.** El método y la regla se guardaron en Git antes
  de la prueba. Solo un detalle se definió después: que el año siguiente del
  café, que no cumple la regla, no impida mostrar el segundo.

## 10. La aplicación web

### Qué hace

La persona elige un cultivo y un municipio, por su nombre o por su departamento.
La aplicación responde con una página corta, y cada cifra abre su explicación:

- **El nivel de la zona,** bajo, medio o alto, a partir de los diez municipios
  más cercanos con el cultivo. Solo se muestra para un cultivo cuando la prueba
  de ubicación lo respalda. Si no, la aplicación dice que no lo sabe.
- **La predicción** de los próximos años como un rango, siempre con las veces
  que esos rangos acertaron y su peor año.
- **La historia** del rendimiento del municipio, en la misma gráfica, y una
  etiqueta de la calidad de sus datos.
- **El entorno:** aptitud de la UPRA, lluvia mensual y el calentamiento
  observado, expresado también como el cambio de altitud al que equivale.
- **Una comparación** de hasta cuatro municipios, con sus historias y sus
  predicciones en una sola gráfica. Dice cada cuánto, en años pasados, rindió
  más el favorito de las parejas con una diferencia parecida, y cuál tiene menos
  riesgo, solo donde las pruebas lo respaldan. Cada cultivo tiene su propia
  comparación, porque los rendimientos del café y del cacao no se pueden
  comparar.
- **Una calculadora de rentabilidad.** La persona escribe las hectáreas en
  producción, los gastos del año y el precio de venta, en pesos o en dólares. La
  aplicación responde con la ganancia de la cosecha baja, la central y la alta
  de la predicción, el precio mínimo que cubre los gastos y las veces que la
  predicción acertó. El café se convierte de verde a pergamino seco, que es lo
  que vende el caficultor. La cuenta usa el promedio del municipio, no predice
  los precios y no es un consejo de inversión. Las cifras nunca salen del
  navegador.

Las coordenadas y la altitud de un lote son opcionales. Solo cambian el nivel de
la zona y la altitud que se muestra. La historia y la predicción son siempre las
del municipio elegido. Si la cabecera de otro municipio está más cerca, la
aplicación pregunta si se quiere cambiar, porque no conoce los límites
municipales.

Funciona en español y en inglés, en el celular, en modo claro y oscuro, y con el
teclado.

### Cómo está hecha

```mermaid
flowchart LR
  sources[Fuentes públicas] --> data[Proceso: descarga, limpieza, modelos]
  data --> tables[Tablas de resultados y documentos]
  data --> database[(Postgres)]
  database --> backend[API]
  backend --> frontend[Página web]
```

| Parte | Tecnología | Tarea |
| --- | --- | --- |
| `data` | Python, pandas, scikit-learn, LightGBM | Descarga, limpia, entrena, prueba y carga la base de datos |
| `database` | Postgres, Alembic | Define las tablas con migraciones |
| `backend` | FastAPI | Lee la base de datos y evalúa un sitio |
| `frontend` | HTML, CSS y JavaScript, sin framework | Muestra la respuesta |

- **En la aplicación no corre ningún modelo.** Las predicciones solo cambian
  cuando cambian los datos, así que se calculan una vez y se guardan. La
  respuesta es rápida y viene de un método que se probó.
- **Los datos se reemplazan de una sola vez.** Quien está leyendo ve la versión
  anterior o la nueva, nunca una mezcla.
- **Los errores se explican.** Si un punto no está en Colombia, la aplicación
  sugiere la causa habitual: coordenadas invertidas o un signo menos que falta.
- **Privacidad.** Las coordenadas pueden señalar el terreno de alguien. No se
  guardan, ni en el servidor ni en el navegador, no quedan en los registros del
  sistema y nunca viajan en una dirección web.
- **Sin consejos.** No recomienda invertir ni promete una cosecha.
- **Comprobaciones.** Cada cambio pasa pruebas del estilo, los tipos, el idioma,
  los cálculos, la base de datos y la aplicación completa.

## 11. Qué le puede servir a cada organización

- **UPRA y Ministerio de Agricultura.** La auditoría da, por cultivo y año, el
  porcentaje de municipios que repiten o ajustan su rendimiento, y la lista de
  registros dudosos. Publicar si cada cifra se midió, se estimó, se copió o se
  ajustó, y qué cambió en 2019, haría que las EVA fueran mucho más útiles para
  predecir.
- **Federación Nacional de Cafeteros.** Su producción mensual se conoce antes
  que las EVA y puede corregir el nivel nacional de un año. Unos rendimientos
  abiertos por municipio, edad y variedad permitirían la prueba que falta aquí.
- **AGROSAVIA y FINAGRO.** Los suelos y el crédito no mostraron una mejora
  demostrable al agregarlos por municipio. Con resultados por lote, o con más
  años de crédito, la pregunta se puede volver a hacer con el mismo código.
- **Alcaldías, gobernaciones, asociaciones y asistencia técnica.** El rango de
  cada municipio es una referencia para comparar una finca, no una meta. El
  ancho del rango importa tanto como su centro.
- **Investigadores.** La brecha entre la división al azar y los años futuros, el
  placebo y la regla simple de repetir el último año son comprobaciones que
  puede copiar cualquier estudio con las EVA.

## 12. Límites

- Los rendimientos son estimaciones municipales que alguien reportó. No son
  mediciones en lotes, y no están documentadas las razones de los valores
  repetidos.
- Hay 19 años de rendimientos y 13 para probar. El clima de
  un año es parecido en buena parte del país, así que hay menos casos
  independientes que filas.
- El clima y la altitud son los de la cabecera municipal. En la montaña, una
  finca puede estar mucho más arriba o más abajo.
- No se encontraron datos abiertos por municipio y año sobre la edad y la
  variedad de las plantas, que importan mucho. Tampoco se estudiaron las plagas,
  la renovación ni la fertilización.
- Las probabilidades entre dos municipios son las de todas las parejas con una
  diferencia parecida, no las de esos dos. Hablan de promedios reportados, no de
  lotes.
- Un rendimiento alto no dice nada sobre costos, calidad, precios o ganancias.
  La calculadora de la aplicación solo conoce los gastos y el precio que escribe
  la persona, y los aplica al promedio del municipio.
- Que un rango haya sido confiable en el pasado no garantiza que lo sea en el
  futuro, sobre todo si el sistema de reporte vuelve a cambiar.

## 13. Próximos pasos

Nada de esto se ha hecho. Está ordenado según qué tan directamente ataca los
límites anteriores.

1. **Mejores rendimientos.** Conseguir mediciones de lotes reales, de
   cooperativas, centros de investigación o productores voluntarios, con la
   fecha, el área, la altitud, la edad y la variedad. Incluso una muestra
   pequeña ayudaría a ver qué tan lejos está la cifra municipal del campo.
2. **Entender los valores reportados.** Preguntarles a quienes producen las EVA
   por qué hay valores que se repiten o cambian por el mismo factor, y marcarlos
   en el origen.
3. **El clima donde está el cultivo.** Reemplazar el clima de la cabecera
   municipal por el de las áreas que la UPRA clasifica como aptas, a su altitud,
   con mallas más finas o estaciones meteorológicas.
4. **Imágenes de satélite.** Los índices de vegetación podrían describir cada
   año del cultivo sin depender de lo que se reporta. El café y el cacao bajo
   sombra son difíciles de reconocer, así que primero hacen falta lotes de
   referencia.
5. **Mejores límites en los años malos.** Los errores llegan juntos en el mismo
   año. Unos modelos con un efecto para todo el país, o unos límites que
   reaccionen a él, podrían mejorar los peores años, que son el punto débil de
   la predicción.
6. **Más años hacia adelante.** Cada año nuevo de las EVA agrega una prueba. La
   regla ya decide por sí sola si la aplicación puede mostrar un año más.
7. **Del rendimiento a la decisión.** La calculadora cubre un año con las
   cifras de la persona. Para hablar del riesgo o de la ganancia de una siembra
   nueva hacen falta costos medidos, el rango de los precios, la calidad y los
   años sin cosecha después de sembrar.
8. **Probar con la gente.** Ver si productores y técnicos entienden un rango y
   su confiabilidad, y qué deciden con ellos.
9. **Otros cultivos.** Las EVA cubren muchos más. El código separa cada fuente,
   modelo y prueba, así que otro cultivo es, sobre todo, una nueva configuración
   y una nueva auditoría.

Toda idea nueva debería seguir el mismo orden: escribir el método y la regla,
guardarlos, y solo entonces mirar el resultado.

## 14. Cómo repetirlo

Solo se necesita Docker. `docker compose up --build` descarga los datos, repite
el análisis, escribe las tablas y este documento, y abre la aplicación. Las
versiones de los programas y la semilla son fijas. Un año nuevo de las EVA se
agrega sin cambiar el código. Las instrucciones de uso, en inglés, están en
[README.md](../README.md).

## Apéndice: el entrenamiento en detalle

Este apéndice es para quien quiera seguir o repetir el entrenamiento. Las rutas
están dentro de `data/src`. El análisis completo tiene unos 4.131
entrenamientos. No se guarda ningún modelo, pero sí las predicciones de los más
lentos. Solo se vuelven a usar cuando el código del modelo, su configuración,
las librerías y todos los valores de los datos son los mismos, así que el
resultado es igual al de entrenar de nuevo.

### Filas

Hay modelos separados para café y cacao. Lo que se predice es el rendimiento en
toneladas por hectárea, sin transformarlo, y todas las filas pesan lo mismo. Una
fila necesita un rendimiento en el año anterior, así que el primer año de la
serie solo sirve como historia.

| Cultivo | Filas | Municipios | Departamentos | Años |
| --- | --- | --- | --- | --- |
| café | 10.876 | 656 | 24 | 2008-2025 |
| cacao | 8.934 | 621 | 31 | 2008-2025 |

### Variables de cada bloque

| Bloque | Variables | Cuáles son |
| --- | --- | --- |
| Historia | 12 | Rendimiento de uno, dos y tres años antes; promedio de esos tres; promedio y desviación estándar de todos los rendimientos anteriores; número de registros anteriores; logaritmo del área cosechada y del área sembrada del año anterior; latitud, longitud y altitud |
| Ubicación | 3 | Latitud, longitud y altitud. También están en la historia |
| Clima | 21 | Siete variables de NASA POWER en tres fases (floración, llenado y cosecha): lluvia, temperatura media, máxima y mínima, humedad relativa, radiación solar y humedad del suelo |
| ENSO | 3 | ONI en las tres fases |
| Clima medio del sitio | 7 | Promedio de cada variable de NASA POWER en 1991-2006 |
| Lluvia de CHIRPS | 3 | Lluvia en las tres fases |
| Aptitud | 5 | Porcentaje del área en cada clase de la UPRA: alta, media, baja, no apta y excluida |
| Suelos | 7 | Mediana de pH, materia orgánica, fósforo, aluminio, calcio, magnesio y potasio |
| Crédito | 1 | Crédito del año anterior por cada hectárea cosechada |
| Precios | 2 en café, 1 en cacao | Precio mundial del año anterior frente al promedio de los tres años previos a ese, como diferencia de logaritmos. En café, también el precio interno |
| Tecnología | 2, solo en café | Porcentaje de cafetales tradicionales y de cafetales envejecidos en el departamento, el año anterior |

El panel con efectos fijos solo usa 9 variables del clima: lluvia, temperatura
media y radiación en las tres fases. El código está en `transforms/features` y
`transforms/climate`.

### Hiperparámetros

| LightGBM | Árboles | Hojas | Mínimo de filas por hoja |
| --- | --- | --- | --- |
| usado | 300 | 15 | 40 |
| más simple | 150 | 7 | 80 |
| más complejo | 600 | 31 | 20 |

Lo demás es igual en las tres versiones de LightGBM: tasa de aprendizaje de
0,03, el 80% de las filas y el 80% de las variables sorteadas para cada árbol, y
una penalización L2 de 5. No hay parada temprana. LightGBM maneja por sí mismo
los datos faltantes.

Ridge rellena cada dato faltante con la mediana de sus filas de entrenamiento,
luego estandariza las variables, y prueba estas penalizaciones:
10 (usado), 1 (menos regularizado), 300 (más regularizado).
Las medianas y las escalas se aprenden solo de las filas de entrenamiento.

No se buscó ningún hiperparámetro con los datos. Las variantes solo se usan para
comprobar las conclusiones sobre el clima. El código está en
`modeling/models/learners.py`.

### Qué filas entrenan y cuáles se prueban

En la prueba principal, cada año lo predicen modelos que solo vieron los años
anteriores:

| Año probado | Entrena con | Filas de entrenamiento, café | Filas probadas, café | Filas de entrenamiento, cacao | Filas probadas, cacao |
| --- | --- | --- | --- | --- | --- |
| 2013 | 2008-2012 | 2.963 | 566 | 2.054 | 477 |
| 2014 | 2008-2013 | 3.529 | 593 | 2.531 | 497 |
| 2015 | 2008-2014 | 4.122 | 595 | 3.028 | 499 |
| 2016 | 2008-2015 | 4.717 | 594 | 3.527 | 500 |
| 2017 | 2008-2016 | 5.311 | 598 | 4.027 | 509 |
| 2018 | 2008-2017 | 5.909 | 600 | 4.536 | 528 |
| 2019 | 2008-2018 | 6.509 | 600 | 5.064 | 515 |
| 2020 | 2008-2019 | 7.109 | 619 | 5.579 | 546 |
| 2021 | 2008-2020 | 7.728 | 625 | 6.125 | 552 |
| 2022 | 2008-2021 | 8.353 | 631 | 6.677 | 558 |
| 2023 | 2008-2022 | 8.984 | 628 | 7.235 | 563 |
| 2024 | 2008-2023 | 9.612 | 628 | 7.798 | 566 |
| 2025 | 2008-2024 | 10.240 | 636 | 8.364 | 570 |

Todas las pruebas del clima, con los modelos que se entrenan en cada división.
Las reglas simples no aparecen porque no aprenden nada:

| Prueba | Divisiones, café | Divisiones, cacao | Modelos entrenados |
| --- | --- | --- | --- |
| años futuros | 13 | 13 | ridge: historia; ridge: historia+clima; lgbm: historia; lgbm: historia+clima+ENSO; lgbm: solo clima; panel de efectos fijos + clima |
| municipio no visto, con su propia historia | 5 | 5 | ridge: historia; ridge: historia+clima; lgbm: historia; lgbm: historia+clima+ENSO |
| municipio no visto, sin historia | 5 | 5 | ridge: ubicación; ridge: ubicación+clima; lgbm: ubicación; lgbm: ubicación+clima+ENSO; lgbm: solo clima |
| departamento no visto, con su propia historia | 24 | 31 | ridge: historia; ridge: historia+clima; lgbm: historia; lgbm: historia+clima+ENSO |
| departamento no visto, sin historia | 24 | 31 | ridge: ubicación; ridge: ubicación+clima; lgbm: ubicación; lgbm: ubicación+clima+ENSO; lgbm: solo clima |
| división al azar | 5 | 5 | ridge: historia; ridge: historia+clima; lgbm: historia; lgbm: historia+clima+ENSO; lgbm: solo clima |

- **Municipios no vistos:** se barajan y se dividen en cinco grupos. Cada grupo
  se prueba una vez con modelos entrenados con los otros cuatro.
- **Departamentos no vistos:** cada uno se prueba con modelos entrenados con los
  demás.
- **División al azar:** las filas se barajan y se dividen en cinco grupos.
- «Con su propia historia» conserva como variables los rendimientos pasados del
  lugar. «Sin historia» solo da su ubicación, y el clima en algunos modelos.
- Estas pruebas, excepto la primera, mezclan años pasados y futuros. Responden
  sobre lugares, no sobre el futuro.

El código está en `modeling/evaluation/schemes.py` y
`services/experiments/model_specs.py`.

### Combinaciones de cada experimento

- **Clima:** cada modelo se entrena sin clima y con clima sobre las mismas
  filas. Ridge recibe la historia, o la historia y el clima. LightGBM recibe
  además el ENSO junto con el clima. También se entrenan LightGBM solo con el
  clima, su promedio en el sitio y el ENSO, y el panel.
- **Reentrenado:** los años futuros se repiten sin 2019, y también sin los años
  con un ajuste uniforme. Se quitan del entrenamiento y de la prueba. Los años
  ajustados son: en café, 2014, 2016, 2018, 2020, 2024; en cacao, ninguno.
- **Variantes:** la misma comparación en años futuros, con las dos variantes de
  ridge y las dos de LightGBM.
- **Placebo:** LightGBM con historia, clima y ENSO en años futuros, una vez con
  el clima real y 30 veces con años enteros de clima
  barajados, en el entrenamiento y en la prueba.
- **Otros datos abiertos:** ridge y LightGBM en años futuros con la historia
  sola, y con la historia y un bloque a la vez. Los bloques no se combinan.
- **Producción nacional,** solo en café y con un año menos de prueba: ridge y
  LightGBM con la historia sola, con la producción del año completo, con la que
  va hasta septiembre, con el clima, y con el año completo y el clima. La regla
  que corrige el último rendimiento no necesita entrenamiento.
- **Ubicación:** lo que se predice es el rendimiento relativo medio de cada
  municipio con al menos tres años de datos. Se usan ridge y LightGBM con la
  ubicación, y LightGBM también con la aptitud y el clima medio. Los municipios
  se dejan por fuera en diez grupos, y los departamentos, uno por uno. Esto se
  repite en cuatro combinaciones de periodos: todos los años; hasta 2018; desde
  2019; y entrenar hasta 2018 para predecir desde 2019, que es la decisiva.
- **Año siguiente:** los tres métodos usan la historia. Uno es ridge; los otros
  dos comparten cinco modelos LightGBM, uno para cada cuantil.
- **Varios años:** cinco modelos LightGBM para cada número de años hacia
  adelante y cada año probado, y otros cinco, con todos los años conocidos, para
  cada predicción que se muestra.

Un rango probado necesita además al menos tres años anteriores de errores para
corregirse, así que empieza más tarde que las predicciones:

| Años hacia adelante | Para predecir un año, entrena con rendimientos hasta | Años predichos | Años con un rango probado |
| --- | --- | --- | --- |
| 1 | 1 año antes | 2013-2025 | 2016-2025 |
| 2 | 2 años antes | 2014-2025 | 2018-2025 |
| 3 | 3 años antes | 2015-2025 | 2020-2025 |
| 4 | 4 años antes | 2016-2025 | 2022-2025 |
| 5 | 5 años antes | 2017-2025 | 2024-2025 |

### Cuántos modelos se entrenan

| Experimento | Café | Cacao | Total |
| --- | --- | --- | --- |
| Clima, en las seis pruebas | 364 | 427 | 791 |
| Clima, reentrenado sin los años dudosos | 80 | 48 | 128 |
| Variantes de los hiperparámetros | 104 | 104 | 208 |
| Placebo | 403 | 403 | 806 |
| Otros datos abiertos | 234 | 208 | 442 |
| Producción nacional | 120 | 0 | 120 |
| Ubicación | 408 | 492 | 900 |
| Predicción del año siguiente, tres métodos | 78 | 78 | 156 |
| Predicción de varios años | 285 | 295 | 580 |

Algunos son el mismo modelo en otro experimento, y se entrena una sola vez. El
número de ubicación es aproximado, porque los departamentos con datos suficientes
cambian según el periodo. Aparte de estos, el panel de la sección 6 también se
ajusta a todas las filas para separar el clima nacional del local: con efectos
de municipio, y con efectos de municipio y de año, cada uno con el clima real y
con 300 barajadas.

### Azar y repetición

- La semilla de los modelos, las divisiones y los intervalos es 20240501. Las
  barajadas del placebo y del panel usan las semillas 0, 1, 2 y así
  sucesivamente.
- Cada LightGBM usa un solo hilo y su modo determinista. Los modelos se entrenan
  en paralelo, y eso no cambia el resultado.
- Los intervalos del 95% tienen 2.000 sorteos. No vuelven a entrenar: sortean
  años y municipios, o departamentos para la ubicación, entre las predicciones
  que ya se hicieron.
- La precisión se calcula con todas las filas probadas juntas, no como el
  promedio de cada año.
- `docs/results/predictions.parquet` tiene todas las predicciones de las pruebas
  del clima, por cultivo, municipio, año, prueba y modelo.

## Términos

- **Rendimiento:** producción dividida por área cosechada, en toneladas por
  hectárea (t/ha).
- **EVA:** Evaluaciones Agropecuarias Municipales, las estimaciones oficiales de
  área y producción de cada año.
- **Regla simple** (*baseline*): un cálculo sencillo que un modelo tiene que
  superar.
- **Intervalo de confianza (IC) del 95%:** los valores que son compatibles con
  los datos. Si incluye el cero, puede que el efecto no exista.
- **Cuantil:** el valor que deja por debajo un porcentaje dado de los casos.
- **Cobertura:** porcentaje de los rendimientos reales que quedaron dentro del
  rango.
- **Pérdida pinball:** error de un rango. Crece cuando el rango se equivoca y
  también cuando es demasiado amplio, así que es mejor una más baja.
- **Correlación de Spearman, o de orden:** dice si dos listas tienen el mismo
  orden. 1 es el mismo orden y 0 es ninguna relación.
- **Tercil:** cada uno de tres grupos del mismo tamaño: bajo, medio y alto.
- **ENSO:** el ciclo de El Niño y La Niña, que mide el ONI.

## Referencias

- Funk, C. y otros (2015). The climate hazards infrared precipitation with
  stations: a new environmental record for monitoring extremes. *Scientific
  Data*, 2.
- Hoerl, A. E. y Kennard, R. W. (1970). Ridge regression: biased estimation for
  nonorthogonal problems. *Technometrics*, 12(1).
- Ke, G. y otros (2017). LightGBM: a highly efficient gradient boosting decision
  tree. *Advances in Neural Information Processing Systems*, 30.
- Romano, Y., Patterson, E. y Candès, E. (2019). Conformalized quantile
  regression. *Advances in Neural Information Processing Systems*, 32.
