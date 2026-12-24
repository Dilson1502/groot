"""El historial no puede usar información del año que se predice."""

import numpy as np
import pandas as pd
import pytest

from rendimiento.datos import variables


def _datos():
    return pd.DataFrame({
        "cod": ["05001"] * 4 + ["05002"] * 2, "anio": [2010, 2011, 2012, 2014, 2010, 2011],
        "rend": [1.0, 2.0, 3.0, 9.0, 0.5, 0.7], "cosechada": 100.0, "sembrada": 120.0})


def test_historial_calcula_rezagos_por_anio_calendario():
    tabla = variables.historial(_datos())
    assert tabla.loc[2, ["lag1", "lag2"]].to_list() == [2.0, 1.0]
    assert np.isnan(tabla.loc[3, "lag1"])  # No hay 2013: no se salta a 2012.
    assert tabla.loc[3, "lag2"] == 3.0
    assert tabla.loc[3, "media_hist"] == pytest.approx(2.0)
    assert np.isnan(tabla.loc[4, "media_hist"])  # No se mezcla con el otro municipio.


def test_historial_no_cambia_si_cambia_el_futuro():
    datos = _datos()
    antes = variables.historial(datos)
    datos.loc[datos["anio"] >= 2012, ["rend", "cosechada", "sembrada"]] *= 7
    despues = variables.historial(datos)
    hasta_2012 = datos["anio"] <= 2012
    pd.testing.assert_frame_equal(antes[hasta_2012], despues[hasta_2012])
