"""Lo que la Mediateca ofrece a los demás módulos: la capacidad «medios.v2» y el resolutor de «foto»
(fase 10.2b de docs/plataforma/propuesta-repositorios.md de Qillqa, 2026-10-20).

Nadie fuera de la Mediateca importa `rikchay/fototeca.py` ni `rikchay/modelos.py`: piden «medios.v2» al
anfitrión (`tiqsi.modulo.Perezosa("medios.v2")`) y usan SOLO lo que esta lista declara. Es la superficie del
contrato: la Mediateca puede cambiar por dentro sin romper a nadie mientras esto no cambie.

La versión 1 incluía sus MODELOS, porque Prensa, la Semana y el ingreso de documentos consultaban sus tablas
directamente. Desde el 2026-10-21 esas consultas son operaciones de la Mediateca y todos usan «medios.v2», sin
modelos; la v1 quedó ofrecida sin uso hasta extraer la Mediateca y se retiró el 2026-11-12 (auditoría de
integraciones de Qillqa, pendiente 14: nadie la pedía, lo vigilaba la prueba de fronteras de Qillqa).

Desde el 2026-11-10 la v2 suma las consultas del bot del chat y de Telegram (`CONSULTAS`, en `rikchay/consultas.py`):
buscar fotos y videos, lo último subido, la ficha de un medio con su versión liviana para adjuntar, los álbumes y los
medios que se usan en algo de otro módulo. Solo lectura; lo que ya había no cambia.
"""
from __future__ import annotations

from rikchay import modelos as mm
from rikchay import fototeca as ft
from rikchay import editores as fe
from rikchay import consultas as fc

FUNCIONES = (
    # registrar y leer originales
    "registrar", "huella", "admitido", "es_video", "ruta_original", "raiz", "carpeta_temporal",
    "MAX_FOTO", "MAX_VIDEO", "ErrorFototeca",
    # derivados, ajustes y exportación
    "derivado", "exportar", "PRESETS", "clave_ajustes", "normalizar_ajustes", "version_editada",
    # metadatos y vínculos
    "normalizar_lista", "con_vinculo", "estado_desde_semana", "estado_hacia_semana",
)
# Las operaciones para los editores del estudio (editores E2b, 2026-10-20; rikchay/editores.py): cada una con
# su propia sesión. Con ellas, Prensa y los editores ya no tocan las tablas de la Mediateca.
EDITORES = ("fotos_para_editor", "foto_vigente", "pieza_vigente", "ingresar")


# «medios.v2» (2026-10-21): sin MODELOS ni las funciones que reciben una sesión de su base (registrar, version_editada,
# con_vinculo): quien la usa pide operaciones, y la Mediateca abre su sesión. (La v1, con sus modelos, se retiró el
# 2026-11-12: nadie la pedía.)
FUNCIONES_V2 = tuple(f for f in FUNCIONES if f not in ("registrar", "version_editada", "con_vinculo")) + (
    "registrar_archivo", "fotos_vigentes", "llevar_a", "vincular", "huella_de_archivo", "album", "renombrar_album")
# Las consultas para quien pregunta desde fuera de la pantalla (el bot del chat y de Telegram; 2026-11-10,
# rikchay/consultas.py): solo lectura, cada una con su sesión. Se suman a la v2: nada de lo anterior cambia.
CONSULTAS = ("buscar", "ultimos", "ficha_medio", "albumes", "medios_de_uso")
# Lo que nada usa, su papelera y el borrado definitivo («Datos y almacenamiento» de Qillqa, 2026-11-23; rikchay/limpieza.py).
LIMPIEZA = {"sin_uso": "sin_uso", "papelera_lote": "a_la_papelera", "restaurar_lote": "restaurar", "en_papelera": "en_papelera",
            "purgar": "purgar"}


class _MediosV2:
    """La superficie de «medios.v2»: lo de la v1 que no toca sus tablas, sus operaciones para los editores, las de la
    Semana y el ingreso, y las consultas del bot. Rechaza lo no declarado (los modelos, entre ello)."""

    def __getattr__(self, nombre: str):
        if nombre in CONSULTAS:
            return getattr(fc, nombre)
        if nombre in LIMPIEZA:
            from rikchay import limpieza

            return getattr(limpieza, LIMPIEZA[nombre])
        if nombre in EDITORES or nombre in ("registrar_archivo", "fotos_vigentes", "llevar_a", "vincular",
                                            "huella_de_archivo", "album", "renombrar_album"):
            return getattr(fe, nombre)
        if nombre in FUNCIONES_V2:
            return getattr(ft, nombre)
        raise AttributeError(f"«{nombre}» no es parte de «medios.v2» (rikchay/contrato.py)")

    def __dir__(self):
        return sorted((*FUNCIONES_V2, *EDITORES, *CONSULTAS, *LIMPIEZA))


V2 = _MediosV2()


async def resolver_foto(ident: str) -> dict | None:
    """«fototeca:foto:<id>» → {titulo, estado}: el rótulo con que otro módulo muestra una foto vinculada."""
    from sqlalchemy import select

    from rikchay.db import SesionMediateca

    if not ident.isdigit():
        return None
    async with SesionMediateca() as sesion:
        f = (await sesion.execute(select(mm.Foto).where(mm.Foto.id == int(ident)))).scalar_one_or_none()
    if f is None:
        return None
    return {"titulo": f.titulo or f.nombre_original or f"Foto {f.id}", "estado": f.estado,
            "en_papelera": f.eliminada_en is not None}
