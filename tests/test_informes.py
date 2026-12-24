"""Pruebas de los datos que consume la app."""

import numpy as np
import pytest

from rendimiento.experimentos import ubicacion
from rendimiento.informes import app


def test_topojson_une_arcos_e_invierte_los_negativos():
    topologia = {
        "transform": {"scale": [1, 1], "translate": [10, 20]},
        "arcs": [[[0, 0], [2, 0]], [[0, 0], [0, 2], [2, -2]]],
    }
    # Va por el arco 0 y vuelve por el arco 1 al revés.
    anillos = app.anillos_topojson(topologia, {"type": "Polygon", "arcs": [[0, -2]]})
    assert anillos == [[[10, 20], [12, 20], [10, 22], [10, 20]]]


@pytest.mark.parametrize("marcas, esperada", [
    ([""] * 10, "buena"), (["copiado"] * 3 + [""] * 7, "regular"),
    (["ajustado"] * 5 + [""] * 5, "baja"), ([""] * 3, "insuficiente")])
def test_calidad_del_dato(marcas, esperada):
    assert app.calidad_del_dato([[2010 + i, 1.0, 5, m] for i, m in enumerate(marcas)]) == esperada


def test_resumen_ordenamiento_distingue_orden_de_nivel():
    real = np.linspace(0.5, 1.5, 90)
    dep = np.repeat([f"{i:02d}" for i in range(9)], 10)
    # Orden perfecto con un nivel muy desplazado: Spearman 1 y R² negativo.
    resumen = ubicacion.resumen_ordenamiento(real, real + 2, dep)
    assert resumen["spearman"] == pytest.approx(1)
    assert resumen["R2"] < 0
    assert resumen["pct_alto_acertado"] == 100
    assert resumen["tercio_alto"] > resumen["tercio_bajo"]
    assert "spearman" not in ubicacion.resumen_ordenamiento(real, real, dep, ordena=False)
