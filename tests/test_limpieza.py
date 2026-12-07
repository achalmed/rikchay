"""Lo que nada usa en la Mediateca (2026-11-23): la certeza alta solo para lo rechazado; lo demás, a revisar."""
from types import SimpleNamespace as N

from rikchay import contrato
from rikchay.limpieza import motivo_sin_uso


def _foto(**k):
    base = dict(eliminada_en=None, vinculos=[], album_id=None, ambito="actividad", favorita=False, calificacion=0, seleccion="",
                estado="por_revisar")
    return N(**{**base, **k})


def test_lo_que_se_usa_no_es_candidato():
    assert motivo_sin_uso(_foto(), usos=1, en_version=False) is None
    assert motivo_sin_uso(_foto(), usos=0, en_version=True) is None
    for cambio in ({"vinculos": [{"tipo": "semana"}]}, {"album_id": 3}, {"ambito": "marca"}, {"ambito": "prensa"},
                   {"favorita": True}, {"calificacion": 2}, {"seleccion": "aceptada"}, {"estado": "publica"},
                   {"eliminada_en": "ya"}):
        assert motivo_sin_uso(_foto(**cambio), 0, False) is None, cambio


def test_rechazada_es_certeza_alta_lo_demas_revisar():
    assert motivo_sin_uso(_foto(seleccion="rechazada"), 0, False)[0] == "alta"
    assert motivo_sin_uso(_foto(), 0, False)[0] == "revisar"
    assert motivo_sin_uso(_foto(seleccion="pendiente"), 0, False)[0] == "revisar"


def test_el_contrato_ofrece_la_limpieza():
    for nombre in ("sin_uso", "papelera_lote", "restaurar_lote", "en_papelera", "purgar"):
        assert callable(getattr(contrato.V2, nombre)) and nombre in dir(contrato.V2)
