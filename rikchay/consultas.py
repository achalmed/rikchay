"""rikchay/consultas.py — lo que la Mediateca responde a quien pregunta desde fuera de su pantalla (el bot del chat y
de Telegram), por «medios.v2» (2026-11-10).

Solo lectura. Cada operación abre su propia sesión de la base de la Mediateca y devuelve diccionarios y listas planos:

- `buscar(texto, tipo, etiqueta, persona, lugar, desde, hasta, solo_oficiales, …)`: fotos y videos con los filtros de
  la pantalla (`ft.leer_filtros` y `ft.condiciones`, los de `GET /api/fototeca`). → {total, medios};
- `ultimos(limite, tipo, solo_oficiales)`: lo último que se subió. → {total, medios};
- `ficha_medio(medio_id)`: un medio con la ruta de su versión liviana (la vista de 1600 px; de un video, su cuadro de
  portada) y la de su original, para adjuntarlas;
- `albumes(texto, limite)`: los álbumes y colecciones con cuántos medios tienen. → {total, albumes};
- `medios_de_uso(tipo, referencia, limite, ambito)`: los medios que se usan en algo de otro módulo, con sus rutas; lo
  que un editor exportó para la pieza N de Prensa es tipo «prensa», referencia «pieza:N», ámbito «prensa» (sin el
  ámbito vienen también las fotos de las que partió).

A diferencia de la pantalla, que ignora un filtro mal escrito, aquí se rechaza con `ValueError` y un mensaje para la
persona: en un chat, un filtro ignorado parece una respuesta buena. Los enlaces a la web los arma quien llama (la
Mediateca no sabe en qué dirección la montó su anfitrión).
"""
from __future__ import annotations

import asyncio
import logging
import unicodedata
from datetime import date
from pathlib import Path

from sqlalchemy import and_, func, select

from rikchay import fototeca as ft
from rikchay import modelos as mm
from rikchay.db import SesionMediateca

log = logging.getLogger("qillqa.fototeca")

# Como se escribe en un chat: en singular o en plural, con o sin tilde.
TIPOS = {"foto": "foto", "fotos": "foto", "video": "video", "videos": "video"}
AMBITOS = (*mm.AMBITOS, "todo")
# Un listado para un chat: como mucho estas filas por respuesta.
MAX_LISTA = 50


def _llano(texto) -> str:
    """Minúsculas, sin tildes y sin espacios de sobra: para comparar lo que escribe una persona."""
    sin = unicodedata.normalize("NFD", str(texto or "").strip().lower())
    return " ".join("".join(c for c in sin if unicodedata.category(c) != "Mn").split())


def _fecha(valor) -> date | None:
    """Una fecha AAAA-MM-DD (o un `date`); vacío es «sin fecha»."""
    if valor is None or valor == "":
        return None
    if isinstance(valor, date):
        return valor
    try:
        return date.fromisoformat(str(valor).strip())
    except ValueError:
        raise ValueError(f"No entiendo la fecha «{valor}»: escríbala como AAAA-MM-DD.") from None


def _tipo(valor) -> str:
    if not _llano(valor):
        return ""
    tipo = TIPOS.get(_llano(valor))
    if tipo is None:
        raise ValueError(f"No conozco el tipo «{valor}». Los que hay: {', '.join(ft.MEDIOS)}.")
    return tipo


def _limite(valor, defecto: int) -> int:
    try:
        return max(1, min(int(valor), MAX_LISTA))
    except (TypeError, ValueError):
        return defecto


def _numero(valor, de_que: str) -> int:
    try:
        return int(str(valor).strip().lstrip("#"))
    except (TypeError, ValueError):
        raise ValueError(f"No entiendo el número de {de_que} «{valor}».") from None


def filtros(texto: str = "", tipo: str = "", etiqueta: str = "", persona: str = "", lugar: str = "", desde="",
            hasta="", solo_oficiales: bool = False, album=None, ambito: str = "actividad") -> ft.Filtros:
    """Los filtros de un pedido del chat, como los de la pantalla (`ft.Filtros`). Puro: valida y rechaza con
    `ValueError` lo que no se entiende, en vez de ignorarlo."""
    medio = _tipo(tipo)
    d, h = _fecha(desde), _fecha(hasta)
    if d and h and d > h:
        raise ValueError(f"El rango de fechas está al revés: va del {d.isoformat()} al {h.isoformat()}.")
    amb = _llano(ambito) or "actividad"
    if amb not in AMBITOS:
        raise ValueError(f"No conozco el ámbito «{ambito}». Los que hay: {', '.join(AMBITOS)}.")
    alb = ""
    if album not in (None, ""):
        alb = str(_numero(album, "álbum"))
    return ft.leer_filtros(
        q=str(texto or ""), album=alb, etiqueta=str(etiqueta or ""), persona=str(persona or ""),
        estado="publica" if solo_oficiales else "", desde=d.isoformat() if d else "", hasta=h.isoformat() if h else "",
        medio=medio, ambito=amb, lugar=str(lugar or ""))


def _titulo(f) -> str:
    return f.titulo or Path(f.nombre_original or "").stem or f"{'Video' if f.medio == 'video' else 'Foto'} {f.id}"


def _corta(f, album: str = "") -> dict:
    """Un medio en un renglón de lista: lo que hace falta para nombrarlo y decidir si se abre."""
    tomada = f.tomada_en
    return {
        "id": f.id,
        "medio": f.medio or "foto",
        "titulo": _titulo(f),
        "nombre_original": f.nombre_original or Path(f.archivo).name,
        "descripcion": f.descripcion or "",
        # El momento de la toma, en la hora de la Mediateca.
        "fecha": tomada.astimezone(ft.zona()).isoformat() if tomada else "",
        "lugar": f.lugar or "",
        "etiquetas": list(f.etiquetas or []),
        "personas": list(f.personas or []),
        "estado": f.estado,
        "oficial": f.estado == "publica",
        "album_id": f.album_id,
        "album": album or "",
        "ambito": f.ambito or "actividad",
        "categoria": f.categoria or "",
        "duracion": f.duracion,
        "bytes": f.bytes or 0,
        "archivo": f.archivo,
    }


async def _nombres_de_album(sesion, fotos) -> dict[int, str]:
    ids = sorted({f.album_id for f in fotos if f.album_id})
    if not ids:
        return {}
    filas = (await sesion.execute(select(mm.AlbumFoto).where(mm.AlbumFoto.id.in_(ids)))).scalars().all()
    return {a.id: a.nombre for a in filas}


def _liviana(f) -> str:
    """La ruta de la vista de 1600 px (de un video, su cuadro de portada), creada si falta; «» si no se puede."""
    try:
        return str(ft.derivado(f.archivo, f.sha256, f.ajustes, "vista"))
    except (ft.ErrorFototeca, OSError) as e:
        log.warning("Sin versión liviana del medio %s: %s", f.id, e)
    except Exception:  # noqa: BLE001 — un archivo que Pillow o ffmpeg no leen no tumba la ficha: queda sin adjunto
        log.warning("Sin versión liviana del medio %s", f.id, exc_info=True)
    return ""


def _original(f) -> str:
    """La ruta del original si sigue en el disco; «» si no."""
    try:
        ruta = ft.ruta_original(f.archivo)
    except ft.ErrorFototeca:
        return ""
    return str(ruta) if ruta.is_file() else ""


async def _rutas(f) -> dict:
    """Las rutas del disco del servidor para adjuntar. Pillow y ffmpeg trabajan en un hilo."""
    original = _original(f)
    liviana = await asyncio.to_thread(_liviana, f) if original and (f.medio or "foto") != "documento" else ""
    return {"ruta_liviana": liviana, "ruta_original": original}


async def _listar(f: ft.Filtros, orden: str, limite: int) -> dict:
    cond = ft.condiciones(f)
    async with SesionMediateca() as sesion:
        total = (await sesion.execute(select(func.count(mm.Foto.id)).where(*cond))).scalar_one()
        fotos = (await sesion.execute(
            select(mm.Foto).where(*cond).order_by(*ft.orden(orden)).limit(limite))).scalars().all()
        albumes_ = await _nombres_de_album(sesion, fotos)
    return {"total": int(total or 0), "medios": [_corta(x, albumes_.get(x.album_id, "")) for x in fotos]}


async def buscar(texto: str = "", tipo: str = "", etiqueta: str = "", persona: str = "", lugar: str = "", desde="",
                 hasta="", solo_oficiales: bool = False, album=None, ambito: str = "actividad",
                 orden: str = "reciente", limite: int = 20) -> dict:
    """Fotos y videos con los filtros de la pantalla, sin la papelera ni las versiones editadas. → {total, medios}.

    `texto` busca en título, pie, lugar, cámara, nombre del archivo, etiquetas y personas, sin tildes y por comienzo
    de palabra; `tipo` es foto o video; `etiqueta`, `persona` y `lugar` son el valor exacto, como en las facetas de la
    pantalla; `desde` y `hasta`, el día de la toma (AAAA-MM-DD); `solo_oficiales`, las que están en «publica»; `ambito`,
    actividad (el de fábrica), marca, prensa o todo. `total` cuenta todo lo que coincide; `medios` trae `limite`."""
    if orden not in ft.ORDENES:
        raise ValueError(f"No conozco el orden «{orden}». Los que hay: {', '.join(ft.ORDENES)}.")
    f = filtros(texto, tipo, etiqueta, persona, lugar, desde, hasta, solo_oficiales, album, ambito)
    return await _listar(f, orden, _limite(limite, 20))


async def ultimos(limite: int = 10, tipo: str = "", solo_oficiales: bool = False, ambito: str = "actividad") -> dict:
    """Lo último que se subió (por el momento en que entró, no por el de la toma). → {total, medios}."""
    f = filtros(tipo=tipo, solo_oficiales=solo_oficiales, ambito=ambito)
    return await _listar(f, "subida", _limite(limite, 10))


async def ficha_medio(medio_id) -> dict:
    """Un medio con todo lo que cuenta un chat y sus rutas para adjuntarlo: `ruta_liviana` (JPEG de 1600 px con los
    ajustes; de un video, su cuadro de portada) y `ruta_original`. Una ruta vacía = ese archivo no está.
    `ValueError` si no existe o está en la papelera."""
    n = _numero(medio_id, "medio")
    async with SesionMediateca() as sesion:
        f = await sesion.get(mm.Foto, n)
        if f is None or f.eliminada_en is not None:
            raise ValueError(f"El medio n.º {n} no existe o está en la papelera.")
        album = await sesion.get(mm.AlbumFoto, f.album_id) if f.album_id else None
        usos = (await sesion.execute(
            select(mm.Uso).where(mm.Uso.foto_id == f.id).order_by(mm.Uso.id))).scalars().all()
    creado = f.creado_en
    return {
        **_corta(f, album.nombre if album is not None else ""),
        "ancho": f.ancho or 0,
        "alto": f.alto or 0,
        "camara": f.camara or "",
        "favorita": bool(f.favorita),
        "calificacion": f.calificacion or 0,
        "vinculos": list(f.vinculos or []),
        "usos": [{"tipo": u.tipo, "referencia": u.referencia} for u in usos],
        "subido_por": f.subido_por,
        "subido_en": creado.astimezone(ft.zona()).isoformat() if creado else "",
        **await _rutas(f),
    }


async def albumes(texto: str = "", limite: int = 30) -> dict:
    """Los álbumes y colecciones, los de fecha más reciente primero, con cuántos medios vigentes tiene cada uno.
    `texto` filtra por nombre o descripción, sin tildes ni mayúsculas. → {total, albumes}."""
    vigente = and_(mm.Foto.album_id == mm.AlbumFoto.id, mm.Foto.eliminada_en.is_(None))
    async with SesionMediateca() as sesion:
        filas = (await sesion.execute(
            select(mm.AlbumFoto, func.count(mm.Foto.id)).outerjoin(mm.Foto, vigente)
            .group_by(mm.AlbumFoto.id).order_by(mm.AlbumFoto.fecha.desc(), mm.AlbumFoto.nombre))).all()
    busca = _llano(texto)
    todos = [{"id": a.id, "nombre": a.nombre, "descripcion": a.descripcion or "", "fecha": a.fecha or "",
              "tipo": a.tipo or "actividad", "portada_id": a.portada_id, "medios": int(n or 0)}
             for a, n in filas if not busca or busca in _llano(f"{a.nombre} {a.descripcion or ''}")]
    return {"total": len(todos), "albumes": todos[:_limite(limite, 30)]}


async def medios_de_uso(tipo: str, referencia: str, limite: int = 10, ambito: str = "") -> list[dict]:
    """Los medios vigentes que se usan en `referencia` (un uso de tipo `tipo`), el más reciente primero, cada uno con
    sus rutas para adjuntarlo. Lista vacía si no hay ninguno.

    Al exportar, un editor deja el uso en lo exportado y también en la foto de la que partió (editores.py, `_vincular`):
    `ambito` se queda solo con los de ese ámbito. Lo que un editor exportó para la pieza 7 de Prensa es tipo «prensa»,
    referencia «pieza:7» y ámbito «prensa»; sin `ambito` vienen también las fotos de origen. `ValueError` si el ámbito
    no existe."""
    tipo, referencia = str(tipo or "").strip(), str(referencia or "").strip()
    amb = _llano(ambito)
    if amb and amb not in mm.AMBITOS:
        raise ValueError(f"No conozco el ámbito «{ambito}». Los que hay: {', '.join(mm.AMBITOS)}.")
    if not tipo or not referencia:
        return []
    cond = [mm.Uso.tipo == tipo, mm.Uso.referencia == referencia, mm.Foto.eliminada_en.is_(None)]
    if amb:
        cond.append(mm.Foto.ambito == amb)
    async with SesionMediateca() as sesion:
        fotos = (await sesion.execute(
            select(mm.Foto).join(mm.Uso, mm.Uso.foto_id == mm.Foto.id).where(*cond)
            .order_by(mm.Foto.creado_en.desc(), mm.Foto.id.desc()).limit(_limite(limite, 10)))).scalars().all()
        albumes_ = await _nombres_de_album(sesion, fotos)
    return [{**_corta(f, albumes_.get(f.album_id, "")), **await _rutas(f)} for f in fotos]
