# Rendimiento de café y cacao en Colombia

Proyecto reproducible que estudia el rendimiento municipal de café y cacao con datos abiertos:
cuánto aporta el clima, qué otros datos ayudan y si la ubicación sirve para elegir dónde sembrar.
Las respuestas están en [RESULTADOS.md](RESULTADOS.md) y las decisiones tomadas, en
[DECISIONES.md](DECISIONES.md).

## Uso

Solo hace falta Docker. Levantar todo (descarga, análisis y app en http://localhost:8080):

```sh
docker compose up --build
```

Abrir solo la app, con los datos ya generados:

```sh
docker compose up -d --build --no-deps frontend
```

Detener:

```sh
docker compose down
```

La primera vez descarga unos 2 GB. Las siguientes, salta las fases hechas. Para repetir todo el
análisis sin volver a descargar, define `FORZAR=1` antes de levantar:

```powershell
$env:FORZAR=1; docker compose up --build; Remove-Item Env:FORZAR
```

## Actualizar cada mes

```powershell
$env:ACTUALIZAR=1; docker compose up --build; Remove-Item Env:ACTUALIZAR
```

`up` detiene la app hasta que termina el análisis. Si ya está abierta y prefieres que siga
disponible, usa `docker compose run --rm --build analisis` en lugar de `docker compose up --build`.

Con `ACTUALIZAR=1` el pipeline hace esto, sin tocar el código:

1. Vuelve a pedir las fuentes que publican versiones nuevas: EVA, Federación, ONI, precios,
   crédito, coca, suelos, aptitud, calendario y municipios. Si una falla o llega recortada,
   conserva la copia anterior, y el informe lo dice.
2. Toma como año final el último que las EVA tengan completo. Si aparece un año nuevo, descarga su
   clima y lo añade a las pruebas.
3. Si cambió algún dato, repite la limpieza y la auditoría, entrena de nuevo los modelos y rehace
   las tablas. Si no cambió ninguno, salta el análisis y solo renueva las fechas.
4. Reescribe los datos de la app y `RESULTADOS.md`.

Las EVA se publican una vez al año, así que la mayoría de los meses solo cambian los datos
nacionales y los modelos dan resultados iguales o muy parecidos.

Los modelos se entrenan en cada corrida con semilla e hiperparámetros fijos en el código
(`modelos/aprendizaje.py`). No hay modelos guardados ni pasos manuales.

## Avance y estructura

El avance se escribe en `logs/analisis.log`.

| Carpeta | Contenido |
|---|---|
| `src/rendimiento/descarga` | Una clase por fuente y un descargador reanudable |
| `src/rendimiento/datos` | Lectura y limpieza; variables de historial, clima y contexto |
| `src/rendimiento/modelos` | Líneas base, ridge, LightGBM, panel y vecinos, con una misma interfaz |
| `src/rendimiento/validacion` | Esquemas de validación, métricas e intervalos |
| `src/rendimiento/experimentos` | Un módulo por pregunta |
| `src/rendimiento/informes` | Datos de la app y `RESULTADOS.md` |
| `src/rendimiento/fases.py` | Ejecuta las fases y salta las hechas |
| `app/` | Sitio estático en HTML, CSS y JavaScript, sin compilación |
| `resultados/` | Tablas CSV y Parquet |

Para añadir una fuente, crea una clase con `tareas()` y agrégala a `catalogo()`. Para añadir un
modelo, implementa `ajustar` y `predecir`. Para añadir un experimento, implementa `ejecutar` y
agrégalo a `EXPERIMENTOS`.

## Pruebas

```sh
docker compose run --rm --no-deps analisis pytest -q tests
```

```sh
node --test tests/app/app.test.mjs
```
