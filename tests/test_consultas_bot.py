"""Las consultas de «medios.v2» para el bot del chat y de Telegram (2026-11-10, rikchay/consultas.py): buscar, lo
último subido, la ficha con sus rutas para adjuntar, los álbumes y los medios de un uso. Sin base ni red: la sesión es
un doble que devuelve lo que se le prepara y guarda lo que se le pregunta; los archivos, una carpeta temporal."""
import asyncio
import os
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy.dialects import postgresql

# Sin base: el motor se crea con una dirección que nunca se abre (crear el motor no conecta).
os.environ.setdefault("MEDIATECA_DATABASE_URL", "postgresql+asyncpg://nadie:nada@127.0.0.1:1/rikchay_prueba")

from rikchay import consultas as fc, contrato, fototeca as ft  # noqa: E402


class Resultado:
    def __init__(self, filas):
        self.filas = filas

    def scalars(self):
        return self

    def all(self):
        return self.filas

    def scalar_one(self):
        return self.filas


class Sesion:
    """Devuelve, en orden, lo preparado en `respuestas`; guarda cada consulta para mirarla."""

    def __init__(self, respuestas=(), por_id=None):
        self.respuestas, self.por_id, self.consultas, self.abierta = list(respuestas), por_id or {}, [], 0

    async def __aenter__(self):
        self.abierta += 1
        return self

    async def __aexit__(self, *_):
        return False

    async def get(self, modelo, ident):
        return self.por_id.get((modelo.__name__, ident))

    async def execute(self, consulta):
        self.consultas.append(consulta)
        return Resultado(self.respuestas.pop(0))


def medio(**kw):
    base = dict(id=31, estado="publica", eliminada_en=None, album_id=4, titulo="", nombre_original="IMG_2041.jpg",
                archivo="2026/20261108_101500.jpg", medio="foto", descripcion="", lugar="Plaza mayor",
                etiquetas=["visita"], personas=[], ambito="actividad", categoria="", duracion=None, bytes=2_400_000,
                sha256="ab" * 32, ajustes={}, ancho=4000, alto=3000, camara="", favorita=False, calificacion=0,
                vinculos=[], subido_por=3, tomada_en=datetime(2026, 11, 8, 15, 15, tzinfo=timezone.utc),
                creado_en=datetime(2026, 11, 8, 16, 0, tzinfo=timezone.utc))
    return SimpleNamespace(**{**base, **kw})


def album(**kw):
    base = dict(id=4, nombre="Visita a la institución educativa", descripcion="", fecha="2026-11-08", tipo="actividad",
                portada_id=None)
    return SimpleNamespace(**{**base, **kw})


def con_sesion(monkeypatch, sesion):
    monkeypatch.setattr(fc, "SesionMediateca", lambda: sesion)
    return sesion


def parametros(consulta) -> list:
    return list(consulta.compile(dialect=postgresql.dialect()).params.values())


# --- El contrato -------------------------------------------------------------------------------


def test_medios_v2_declara_las_consultas_y_conserva_lo_que_ya_ofrecia():
    for nombre in ("buscar", "ultimos", "ficha_medio", "albumes", "medios_de_uso"):
        assert getattr(contrato.V2, nombre) is getattr(fc, nombre)
        assert nombre in dir(contrato.V2)
    # Lo anterior sigue igual: «album» (el id de un álbum por su nombre) no es «albumes» (la lista).
    assert contrato.V2.album is contrato.fe.album and contrato.V2.ruta_original is ft.ruta_original
    with pytest.raises(AttributeError):
        contrato.V2.Foto
    # La v1 se retiró el 2026-11-12 (nadie la pedía).
    assert not hasattr(contrato, "V1")


# --- Los filtros -------------------------------------------------------------------------------


def test_los_filtros_del_chat_son_los_de_la_pantalla():
    f = fc.filtros("visita ugel", "Vídeos", etiqueta=" visita ", lugar="Plaza mayor", desde="2026-11-01",
                   hasta="2026-11-09", solo_oficiales=True, album="#4")
    assert (f.q, f.medio, f.etiqueta, f.lugar, f.estado, f.album) == ("visita ugel", "video", "visita", "Plaza mayor",
                                                                   "publica", 4)
    assert (f.desde.isoformat(), f.hasta.isoformat(), f.ambito, f.papelera) == ("2026-11-01", "2026-11-09", "actividad", False)
    assert fc.filtros(tipo="foto", ambito="Todo").ambito == "todo" and fc.filtros().estado == ""


@pytest.mark.parametrize("pedido, mensaje", [
    (dict(desde="8 de noviembre"), "No entiendo la fecha «8 de noviembre»: escríbala como AAAA-MM-DD."),
    (dict(desde="2026-11-09", hasta="2026-11-01"), "El rango de fechas está al revés: va del 2026-11-09 al 2026-11-01."),
    (dict(tipo="audio"), "No conozco el tipo «audio». Los que hay: foto, video."),
    (dict(ambito="radio"), "No conozco el ámbito «radio». Los que hay: actividad, marca, prensa, todo."),
    (dict(album="el de ayer"), "No entiendo el número de álbum «el de ayer»."),
])
def test_un_filtro_que_no_se_entiende_se_rechaza_con_un_mensaje_para_la_persona(pedido, mensaje):
    with pytest.raises(ValueError) as e:
        fc.filtros(**pedido)
    assert str(e.value) == mensaje


def test_un_orden_desconocido_se_rechaza_sin_abrir_la_base(monkeypatch):
    s = con_sesion(monkeypatch, Sesion())
    with pytest.raises(ValueError, match="No conozco el orden «azar»"):
        asyncio.run(fc.buscar(orden="azar"))
    assert s.abierta == 0


# --- Buscar y lo último ------------------------------------------------------------------------


def test_buscar_da_el_total_y_los_medios_con_el_nombre_de_su_album(monkeypatch):
    video = medio(id=32, medio="video", titulo="Saludo del equipo", estado="por_revisar", album_id=None, duracion=41.5)
    s = con_sesion(monkeypatch, Sesion([137, [medio(), video], [album()]]))
    r = asyncio.run(fc.buscar("visita", solo_oficiales=False, limite=500))
    assert r["total"] == 137 and [m["id"] for m in r["medios"]] == [31, 32]
    foto, vid = r["medios"]
    assert foto["titulo"] == "IMG_2041" and foto["album"] == "Visita a la institución educativa" and foto["oficial"]
    assert foto["fecha"].startswith("2026-11-08T") and foto["bytes"] == 2_400_000 and foto["etiquetas"] == ["visita"]
    assert vid["titulo"] == "Saludo del equipo" and vid["album"] == "" and not vid["oficial"] and vid["duracion"] == 41.5
    # Un listado de chat no pasa de 50 por respuesta, se pida lo que se pida.
    cuenta, pagina, _albumes = s.consultas
    assert fc.MAX_LISTA in parametros(pagina) and 500 not in parametros(pagina)
    assert "visita:*" in parametros(cuenta) and "actividad" in parametros(cuenta)


def test_buscar_sin_resultados_no_pregunta_por_albumes(monkeypatch):
    s = con_sesion(monkeypatch, Sesion([0, []]))
    assert asyncio.run(fc.buscar("nada de nada", tipo="video")) == {"total": 0, "medios": []}
    assert len(s.consultas) == 2 and "video" in parametros(s.consultas[0])


def test_ultimos_ordena_por_la_subida_y_admite_solo_oficiales(monkeypatch):
    s = con_sesion(monkeypatch, Sesion([1, [medio(album_id=None)]]))
    r = asyncio.run(fc.ultimos(limite=5, tipo="fotos", solo_oficiales=True))
    assert r["total"] == 1 and r["medios"][0]["id"] == 31
    pagina = s.consultas[1]
    sql = str(pagina.compile(dialect=postgresql.dialect()))
    assert "ORDER BY fototeca_fotos.creado_en DESC" in sql
    assert {"publica", "foto", 5} <= set(parametros(pagina))


# --- La ficha y sus rutas ----------------------------------------------------------------------


def _mediateca(monkeypatch, tmp_path, con_original=True):
    """Una Mediateca en una carpeta temporal: el original (si se pide) y un derivado doblado, sin Pillow."""
    monkeypatch.setattr(ft, "raiz", lambda: tmp_path)
    original = tmp_path / "2026" / "20261108_101500.jpg"
    if con_original:
        original.parent.mkdir(parents=True)
        original.write_bytes(b"original")
    pedidos = []

    def derivado(archivo, sha, ajustes, tipo):
        pedidos.append((archivo, tipo))
        vista = tmp_path / "cache" / tipo / f"{sha[:8]}.jpg"
        vista.parent.mkdir(parents=True, exist_ok=True)
        vista.write_bytes(b"vista")
        return vista

    monkeypatch.setattr(ft, "derivado", derivado)
    return original, pedidos


def test_la_ficha_trae_la_version_liviana_y_el_original_para_adjuntar(monkeypatch, tmp_path):
    original, pedidos = _mediateca(monkeypatch, tmp_path)
    uso = SimpleNamespace(tipo="prensa", referencia="pieza:7")
    con_sesion(monkeypatch, Sesion([[uso]], por_id={("Foto", 31): medio(), ("AlbumFoto", 4): album()}))
    d = asyncio.run(fc.ficha_medio("#31"))
    assert d["id"] == 31 and d["album"] == "Visita a la institución educativa" and (d["ancho"], d["alto"]) == (4000, 3000)
    assert d["usos"] == [{"tipo": "prensa", "referencia": "pieza:7"}] and d["subido_por"] == 3
    assert d["ruta_original"] == str(original)
    assert d["ruta_liviana"].endswith(".jpg") and "/cache/vista/" in d["ruta_liviana"]
    assert pedidos == [("2026/20261108_101500.jpg", "vista")]


def test_sin_el_original_en_el_disco_la_ficha_sale_sin_rutas(monkeypatch, tmp_path):
    _original, pedidos = _mediateca(monkeypatch, tmp_path, con_original=False)
    con_sesion(monkeypatch, Sesion([[]], por_id={("Foto", 31): medio(album_id=None)}))
    d = asyncio.run(fc.ficha_medio(31))
    assert (d["ruta_liviana"], d["ruta_original"], d["album"], d["usos"]) == ("", "", "", [])
    assert pedidos == []


def test_un_original_que_no_se_puede_leer_deja_la_ficha_sin_version_liviana(monkeypatch, tmp_path):
    original, _ = _mediateca(monkeypatch, tmp_path)

    def roto(*_):
        raise ft.ErrorFototeca("No se pudo leer la imagen.")

    monkeypatch.setattr(ft, "derivado", roto)
    con_sesion(monkeypatch, Sesion([[]], por_id={("Foto", 31): medio(album_id=None)}))
    d = asyncio.run(fc.ficha_medio(31))
    assert d["ruta_liviana"] == "" and d["ruta_original"] == str(original)


def test_un_documento_de_marca_no_tiene_version_liviana(monkeypatch, tmp_path):
    _original, pedidos = _mediateca(monkeypatch, tmp_path)
    doc = medio(medio="documento", ambito="marca", categoria="logo", album_id=None)
    con_sesion(monkeypatch, Sesion([[]], por_id={("Foto", 31): doc}))
    d = asyncio.run(fc.ficha_medio(31))
    assert d["ruta_liviana"] == "" and d["ruta_original"] and pedidos == []


@pytest.mark.parametrize("guardado, pedido, mensaje", [
    ({}, 99, "El medio n.º 99 no existe o está en la papelera."),
    ({("Foto", 31): medio(eliminada_en=datetime(2026, 11, 9, tzinfo=timezone.utc))}, 31,
     "El medio n.º 31 no existe o está en la papelera."),
    ({}, "la de ayer", "No entiendo el número de medio «la de ayer»."),
])
def test_la_ficha_de_lo_que_no_hay_se_rechaza_con_un_mensaje(monkeypatch, guardado, pedido, mensaje):
    con_sesion(monkeypatch, Sesion(por_id=guardado))
    with pytest.raises(ValueError) as e:
        asyncio.run(fc.ficha_medio(pedido))
    assert str(e.value) == mensaje


# --- Álbumes y usos ----------------------------------------------------------------------------


def test_los_albumes_se_filtran_sin_tildes_y_cuentan_sus_medios(monkeypatch):
    filas = [(album(), 12), (album(id=5, nombre="Recursos gráficos", tipo="coleccion", fecha=""), 3),
             (album(id=6, nombre="Feria del libro", descripcion="Stand de la institución"), 0)]
    con_sesion(monkeypatch, Sesion([filas]))
    todos = asyncio.run(fc.albumes())
    assert todos["total"] == 3 and [a["medios"] for a in todos["albumes"]] == [12, 3, 0]
    assert todos["albumes"][1] == {"id": 5, "nombre": "Recursos gráficos", "descripcion": "", "fecha": "",
                                   "tipo": "coleccion", "portada_id": None, "medios": 3}
    con_sesion(monkeypatch, Sesion([filas]))
    r = asyncio.run(fc.albumes("INSTITUCION", limite=1))
    assert r["total"] == 2 and [a["id"] for a in r["albumes"]] == [4]


def test_los_medios_de_un_uso_vienen_con_sus_rutas(monkeypatch, tmp_path):
    original, _ = _mediateca(monkeypatch, tmp_path)
    pieza = medio(id=58, ambito="prensa", categoria="post", titulo="Comunicado del lunes", album_id=None)
    s = con_sesion(monkeypatch, Sesion([[pieza]]))
    (m,) = asyncio.run(fc.medios_de_uso("prensa", "pieza:7"))
    assert (m["id"], m["categoria"], m["ruta_original"]) == (58, "post", str(original)) and m["ruta_liviana"]
    assert {"prensa", "pieza:7"} <= set(parametros(s.consultas[0]))


def test_lo_exportado_para_una_pieza_deja_fuera_la_foto_de_origen(monkeypatch):
    """Al exportar, el editor deja el uso «pieza:N» también en la foto de la que partió: con el ámbito, solo lo exportado."""
    s = con_sesion(monkeypatch, Sesion([[], []]))
    asyncio.run(fc.medios_de_uso("prensa", "pieza:7", 5, ambito="Prensa"))
    asyncio.run(fc.medios_de_uso("prensa", "pieza:7", 5))
    con_ambito = str(s.consultas[0].compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}))
    sin_ambito = str(s.consultas[1].compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}))
    assert "fototeca_fotos.ambito = 'prensa'" in con_ambito and "media_usos.referencia = 'pieza:7'" in con_ambito
    assert "fototeca_fotos.ambito" not in sin_ambito.split("WHERE", 1)[1]


def test_un_ambito_que_no_existe_se_rechaza_sin_abrir_la_base(monkeypatch):
    s = con_sesion(monkeypatch, Sesion())
    with pytest.raises(ValueError, match="No conozco el ámbito «noticias»"):
        asyncio.run(fc.medios_de_uso("prensa", "pieza:7", ambito="noticias"))
    assert s.abierta == 0


def test_un_uso_sin_referencia_no_abre_la_base(monkeypatch):
    s = con_sesion(monkeypatch, Sesion())
    assert asyncio.run(fc.medios_de_uso("prensa", "")) == []
    assert s.abierta == 0
