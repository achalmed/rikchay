"""«foto.oficial» (2026-11-09, el tema «Fotos y videos · Oficiales» del chat; Edison: «que todos los temas estén
operativos al 100 %»): la foto que pasa a «publica» se cuenta una vez por la bandeja de la Mediateca, con el sobre de
la plataforma. Sin base: la sesión es un doble que guarda lo que va a la bandeja."""
import asyncio
import os
from datetime import datetime, timezone
from types import SimpleNamespace

# Sin base: la API se importa con una dirección que nunca se abre (crear el motor no conecta).
os.environ.setdefault("MEDIATECA_DATABASE_URL", "postgresql+asyncpg://nadie:nada@127.0.0.1:1/rikchay_prueba")

from rikchay import api, fototeca as ft  # noqa: E402


class Resultado:
    def __init__(self, filas):
        self.filas = filas

    def scalars(self):
        return self

    def all(self):
        return self.filas


class Sesion:
    def __init__(self, fotos=None, albumes=None):
        self.fotos, self.albumes, self.bandeja, self.commits = fotos or [], albumes or {}, [], 0

    async def get(self, _modelo, ident):
        return self.albumes.get(ident)

    async def execute(self, consulta):
        if consulta.__visit_name__ == "insert":
            self.bandeja.append(consulta.compile().params)
            return Resultado([])
        return Resultado(self.fotos)

    async def commit(self):
        self.commits += 1


def foto(**kw):
    base = dict(id=31, estado="publica", eliminada_en=None, album_id=4, titulo="", nombre_original="IMG_2041.jpg",
                archivo="2026/20261108_101500.jpg", medio="foto", tomada_en=datetime(2026, 11, 8, 15, 15, tzinfo=timezone.utc))
    return SimpleNamespace(**{**base, **kw})


def test_la_foto_que_pasa_a_publica_se_cuenta_con_su_original():
    s = Sesion(albumes={4: SimpleNamespace(nombre="SR-05 · Visita a la UGEL")})
    assert asyncio.run(ft.anunciar_oficial(s, foto(), "por_revisar", 3))
    (fila,) = s.bandeja
    assert fila["tipo"] == "foto.oficial" and fila["origen"] == "fototeca"
    sobre = fila["datos"]
    assert sobre["entidad"] == "fototeca:foto:31" and sobre["clave"] == "fototeca:foto:31:oficial" and sobre["usuario_id"] == 3
    assert sobre["datos"] == {"titulo": "IMG_2041", "album": "SR-05 · Visita a la UGEL", "fecha": "2026-11-08T15:15:00+00:00",
                              "archivo": "2026/20261108_101500.jpg", "nombre": "IMG_2041.jpg", "medio": "foto"}


def test_lo_que_ya_era_publico_reservado_o_en_la_papelera_no_se_cuenta():
    s = Sesion()
    assert not asyncio.run(ft.anunciar_oficial(s, foto(), "publica", 3))
    assert not asyncio.run(ft.anunciar_oficial(s, foto(estado="reservada"), "por_revisar", 3))
    assert not asyncio.run(ft.anunciar_oficial(s, foto(eliminada_en=datetime.now(timezone.utc)), "por_revisar", 3))
    assert not s.bandeja
    # Sin álbum y con título: el título y el álbum vacío.
    assert asyncio.run(ft.anunciar_oficial(s, foto(album_id=None, titulo="Juramentación"), "reservada", None))
    assert s.bandeja[0]["datos"]["datos"]["titulo"] == "Juramentación" and s.bandeja[0]["datos"]["datos"]["album"] == ""


def test_marcar_publicas_en_lote_cuenta_solo_las_que_cambian():
    fotos = [foto(id=1, estado="por_revisar", album_id=None), foto(id=2, estado="publica", album_id=None)]
    s = Sesion(fotos=fotos)
    r = asyncio.run(api.cambiar_lote(api.Lote(ids=[1, 2], estado="publica"), SimpleNamespace(id=5, rol="asesor"), s))
    assert r == {"cambiadas": 2} and s.commits == 1
    assert [f["datos"]["entidad"] for f in s.bandeja] == ["fototeca:foto:1"]
