"""LO QUE NADA USA EN LA MEDIATECA, SU PAPELERA Y EL BORRADO DEFINITIVO (2026-11-23, Edison: «eliminar fotos y videos que
nada usa»; «Datos y almacenamiento» de Qillqa los pide por «medios.v2»).

La Mediateca no borra al eliminar: manda a su papelera (`fototeca_fotos.eliminada_en`) y el original queda. Aquí:

- `sin_uso()`: los medios vigentes que nada usa, con el motivo y la certeza. Un medio se USA si tiene un uso registrado
  (`media_usos`: semana, documento, proyecto, prensa, latex, web), un vínculo (`vinculos`), un álbum, una versión (es
  original o derivada de otra), si es de la marca o de Prensa, si alguien lo marcó (favorito, calificación, aceptada) o si
  es público. De lo que queda, la certeza es **alta** solo si una persona lo RECHAZÓ (la selección de digiKam); lo demás
  es **revisar**: una foto de una actividad sin marcas puede ser el único registro de ese día, y no entra en «todo».
  También los ARCHIVOS de la carpeta que ninguna ficha nombra (ni en la papelera), fuera de `cache/`: certeza alta.
- `a_la_papelera(ids)` y `restaurar(ids)`: lo mismo que la papelera de la pantalla, en lote.
- `en_papelera()`: lo que está en la papelera, con la fecha en que entró.
- `purgar(ids)`: el borrado DEFINITIVO de lo que ya está en la papelera (el original del disco y su ficha, con sus usos,
  caras y versiones por la cascada de la base). Lo que no está en la papelera no se toca.

Lo puro (`motivo_sin_uso`) lo prueba tests/test_limpieza.py.
"""
from __future__ import annotations

import asyncio
import logging
import os
from datetime import datetime

from sqlalchemy import select

from rikchay import fototeca as ft
from rikchay import modelos as mm
from rikchay.db import SesionMediateca

log = logging.getLogger("qillqa.mediateca")


def motivo_sin_uso(f, usos: int, en_version: bool) -> tuple[str, str] | None:
    """(certeza «alta» | «revisar», motivo) si el medio `f` no lo usa nada; None si algo lo usa (pura)."""
    if f.eliminada_en is not None or usos or en_version or f.vinculos or f.album_id:
        return None
    if f.ambito in ("marca", "prensa") or f.favorita or (f.calificacion or 0) > 0 or f.seleccion == "aceptada" or f.estado == "publica":
        return None
    if f.seleccion == "rechazada":
        return "alta", "Rechazada en la selección y sin ningún uso, álbum ni vínculo"
    return "revisar", "Sin ningún uso, álbum, vínculo ni marca (puede ser el único registro de una actividad)"


def _ficha(f, certeza: str = "", motivo: str = "") -> dict:
    return {"id": f.id, "archivo": f.archivo, "nombre": f.nombre_original or os.path.basename(f.archivo), "medio": f.medio,
            "bytes": int(f.bytes or 0), "fecha": (f.tomada_en or f.creado_en).isoformat() if (f.tomada_en or f.creado_en) else None,
            "eliminada_en": f.eliminada_en.isoformat() if f.eliminada_en else None, "certeza": certeza, "motivo": motivo,
            "miniatura": f"/api/fototeca/{f.id}/miniatura?v=0"}


def _archivos_en_disco() -> dict[str, tuple[int, float]]:
    base = ft.raiz()
    salida: dict[str, tuple[int, float]] = {}
    if not base.is_dir():
        return salida
    for actual, dirs, archivos in os.walk(base):
        dirs[:] = [d for d in dirs if not d.startswith(".") and not (actual == str(base) and d == "cache")]
        for nombre in archivos:
            if nombre.startswith("."):
                continue
            ruta = os.path.join(actual, nombre)
            try:
                if not os.path.islink(ruta):
                    st = os.stat(ruta)
                    salida[os.path.relpath(ruta, base)] = (st.st_size, st.st_mtime)
            except OSError:
                continue
    return salida


async def sin_uso() -> dict:
    """{raiz, medios: [ficha con certeza y motivo], archivos: [{ruta, bytes, fecha, certeza, motivo}]}. Solo lee."""
    async with SesionMediateca() as sesion:
        fotos = list((await sesion.execute(select(mm.Foto).where(mm.Foto.eliminada_en.is_(None)))).scalars())
        usados = set((await sesion.execute(select(mm.Uso.foto_id))).scalars())
        en_version = set((await sesion.execute(select(mm.Version.original_id))).scalars()) | set(
            (await sesion.execute(select(mm.Version.derivada_id))).scalars())
        nombrados = set((await sesion.execute(select(mm.Foto.archivo))).scalars())
    medios = []
    for f in fotos:
        r = motivo_sin_uso(f, 1 if f.id in usados else 0, f.id in en_version)
        if r:
            medios.append(_ficha(f, *r))
    disco = await asyncio.to_thread(_archivos_en_disco)
    archivos = [{"ruta": ruta, "bytes": peso, "fecha": datetime.fromtimestamp(t).astimezone().isoformat(), "certeza": "alta",
                 "motivo": "Está en la carpeta de la Mediateca y ninguna ficha lo nombra"}
                for ruta, (peso, t) in sorted(disco.items()) if ruta not in nombrados]
    return {"raiz": str(ft.raiz()), "medios": medios, "archivos": archivos}


async def a_la_papelera(ids: list[int]) -> int:
    """A la papelera de la Mediateca (lo mismo que «Eliminar» en su pantalla), en lote. → cuántos."""
    ahora = datetime.now().astimezone()
    async with SesionMediateca() as sesion:
        fotos = list((await sesion.execute(select(mm.Foto).where(mm.Foto.id.in_([int(i) for i in ids]),
                                                                  mm.Foto.eliminada_en.is_(None)))).scalars())
        for f in fotos:
            f.eliminada_en = ahora
        await sesion.commit()
    return len(fotos)


async def restaurar(ids: list[int]) -> int:
    async with SesionMediateca() as sesion:
        fotos = list((await sesion.execute(select(mm.Foto).where(mm.Foto.id.in_([int(i) for i in ids]),
                                                                  mm.Foto.eliminada_en.is_not(None)))).scalars())
        for f in fotos:
            f.eliminada_en = None
        await sesion.commit()
    return len(fotos)


async def en_papelera() -> list[dict]:
    async with SesionMediateca() as sesion:
        fotos = list((await sesion.execute(select(mm.Foto).where(mm.Foto.eliminada_en.is_not(None))
                                            .order_by(mm.Foto.eliminada_en.desc()))).scalars())
    return [_ficha(f) for f in fotos]


async def purgar(ids: list[int]) -> dict:
    """Borra para siempre lo que YA está en la papelera: su original del disco y su ficha. → {medios, bytes}."""
    async with SesionMediateca() as sesion:
        fotos = list((await sesion.execute(select(mm.Foto).where(mm.Foto.id.in_([int(i) for i in ids]),
                                                                  mm.Foto.eliminada_en.is_not(None)))).scalars())
        # Un original que otra ficha también nombra (no debería: el sha es único) no se borra del disco.
        otros = set((await sesion.execute(select(mm.Foto.archivo).where(
            mm.Foto.archivo.in_([f.archivo for f in fotos]), mm.Foto.id.notin_([f.id for f in fotos])))).scalars()) if fotos else set()
        libres = 0
        for f in fotos:
            try:
                ruta = ft.ruta_original(f.archivo)
                if f.archivo not in otros and ruta.is_file():
                    libres += ruta.stat().st_size
                    ruta.unlink()
            except (ft.ErrorFototeca, OSError):
                log.warning("Mediateca: no se pudo borrar el original de %s", f.id, exc_info=True)
            await sesion.delete(f)
        await sesion.commit()
    log.info("Mediateca: %s medios borrados para siempre desde la papelera (%s bytes).", len(fotos), libres)
    return {"medios": len(fotos), "bytes": libres}
