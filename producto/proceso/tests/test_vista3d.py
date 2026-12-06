"""El render del volumen: un cubo visto desde arriba en diagonal sale en el centro, con sus aristas marcadas."""
import numpy as np
from proceso.vista3d import vista


def test_cubo_se_ve_en_el_centro_con_aristas():
    import trimesh
    m = trimesh.creation.box((1, 1, 1))
    I = vista(m.vertices, m.faces, 30, 40, 3.0, (200, 200))
    fondo = (I == I[0, 0]).all(-1)
    assert not fondo[100, 100] and fondo[5, 5]
    assert (I.sum(-1) < 200).any()                        # hay píxeles de arista oscurecidos
    sin = vista(m.vertices, m.faces, 30, 40, 3.0, (200, 200), aristas=None)
    assert (sin.sum(-1) >= 200).all() or sin.sum(-1).min() > I.sum(-1).min()
