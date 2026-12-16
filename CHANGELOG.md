---
tipo: changelog
estado: activo
---
# CHANGELOG — rikchay

## [Unreleased]

- **Prensa ve lo que la Mediateca muestra en «Todas»** (2026-12-15, Edison: «Prensa depende de la Mediateca»).
  `fotos_para_editor(todas=True, limite=None)` devuelve, para el banco de los editores, lo mismo que la lista «Todas»
  (sus filtros por omisión y su orden «Más recientes»), fotos y videos, con fecha, álbum, etiquetas, lugar y pie. Antes
  el banco solo recibía las públicas y las del álbum «Prensa», con tope de 300 (304 frente a 1 146) y sin videos.

- **`favorita` al subir** (2026-12-15): `POST /subir` acepta `favorita=true` y deja marcadas las que llegan (nuevas o
  que ya estaban). Lo manda el Atajo del iPhone que sube solas las favoritas de la galería, con un token de alcance
  «mediateca» de Qillqa, que solo vale en `/subir` y `/existen`.

- **Subir desde el celular, más rápido y siempre con el original** (2026-12-15, Edison: «subo 100 fotos del celular y
  demora mucho»). Medido: el servidor tarda 0,35 s por foto de 12 MP; lo lento era que el navegador revisaba las 100
  huellas antes de mandar la primera. Ahora revisa y envía a la vez: la primera foto sale apenas se sabe que no
  estaba (consultas de duplicados por tandas de 4 y luego de 24), van cuatro a la vez (antes tres) y el porcentaje
  cuenta lo que ya estaba como hecho, así nunca retrocede. Las que ya estaban entran al álbum o a la semana al final.

- **La Mediateca lleva su franja** (2026-12-13, el lenguaje del Inicio de Qillqa, siempre en oscuro): el título, qué se
  está viendo y cuántas fotos son, con el buscador, los filtros, la vista y «Subir» en la misma pieza.

- **Mediateca: la etiqueta sobre la imagen y la ficha al costado** (2026-12-13, Edison, con paneles de ejemplo a la vista:
  neutros, el color lo ponen las fotos; movimiento sutil). Solo web, con la API que ya había.
  - cuadrícula: fotos con esquinas de 8 px y separación pareja; al pie, sobre un degradado suave, lo que ayuda a
    reconocerla (video y duración, documento y tipo, o el lugar; sin lugar, su primera etiqueta; lo que ya dice el filtro
    puesto no se repite) y sus marcas. Con el cursor encima la foto se acerca apenas y asoman «favorita» (con «Deshacer»)
    y «abrir en grande»; con el dedo siguen la casilla y la pulsación larga. Todo es CSS: nada se mide por foto; solo las
    primeras filas entran escalonadas;
  - ficha al costado: en pantalla ancha, elegir una foto la abre junto a la cuadrícula (la foto grande, sus acciones y
    sus datos), con ←/→ se pasa sin cerrarla (cerca del final pide la página siguiente), Esc la cierra y la foto abierta
    lleva un anillo. Se recoge y se recuerda (`rikchay_fototeca_ficha`): recogida, las fotos se abren a pantalla
    completa como antes. Es el mismo `Visor` con `modo="costado"`: acciones y campos se escriben una vez. En el celular
    y en un panel angosto de la vista dividida sigue el visor completo. Marcar caras pasa a la ventana;
  - presentación: título con su línea de contexto (cuántas hay, cuántas marcadas, qué se busca; la cifra llega contando);
  - nada de nubes de pastillas: etiquetas y personas del panel, las facetas del cajón de filtros y «Se usa en» de la
    ficha pasan a listas con su cuenta; los puntos de color del panel, de 20 a 24 px; «Parecidas», con las mismas esquinas.
- **Mediateca: los filtros se ocultan** (2026-12-11, Edison: «ocultar y mostrar secciones… en todos los módulos»): el panel de facetas y álbumes se recoge y deja más fotos por fila.
  Cada elección se recuerda en el equipo; la pieza común es `usePanelRecogido`, `BotonRecoger` y `PestanaPanel` de Tiqsi
  (`tiqsi/web/src/recoger.tsx`). Solo en escritorio.
- **Lo que nada usa, la papelera en lote y el borrado definitivo** (2026-11-23, Edison; `rikchay/limpieza.py`). «medios.v2»
  suma `sin_uso` (los medios vigentes sin uso, álbum, vínculo, versión ni marca de nadie, con su certeza: alta solo si
  alguien los rechazó; y los archivos de la carpeta que ninguna ficha nombra), `papelera_lote`, `restaurar_lote`,
  `en_papelera` y `purgar`, el borrado definitivo de lo que YA está en la papelera (original y ficha). Lo usa «Datos y
  almacenamiento» de Qillqa.

- **Diseño medido en la Mediateca** (2026-11-14). Las vistas ya salían en 0; lo que faltaba estaba en el visor, el
  editor y el celular:
  - visor: «Rechazada» quedaba 3 px corta (cada botón toma ahora el ancho de su palabra), los puntos de color pasan de 22 a
    24 px, las estrellas se anuncian en español al lector de pantalla («1 estrella», «Sin calificar»; MUI decía «1 Star»)
    y el contador ya no se parte en «2 / de / 6» en el celular («2/6» ahí);
  - editor: las seis proporciones del recorte son un control segmentado en dos filas de tres, no una nube de pastillas, y
    la elegida va tenue: la única acción rellena es «Guardar»;
  - panel lateral: el número de la fila elegida, con el puntero encima, subía de 3,96:1 a ≥ 4,5:1;
  - celular: orden, agrupación y copia local van en un botón «Vista» con su menú; la barra pasa de tres filas a dos y las
    fotos empiezan unos 100 px más arriba (Hick).

- **Celular, fase 2** (2026-11-13): en el visor, deslizar a un lado cambia de foto; en la cuadrícula, mantener pulsada una foto la marca y la casilla se toma en 44 px; las filas lejanas no se dibujan (`content-visibility`); la barra de selección respeta el borde seguro; el editor muestra «Restablecer» en cada ajuste cambiado.
### 2026-11-12 · Escala de diseño de Qillqa

- Tamaños y pesos escritos a mano llevados a la escala de `qillqa/frontend/src/diseno.ts` (letra 11 a 24 px; pesos
  400, 600 y 700; el 500 pasa a 400); colores fijos y controles de menos de 24 px corregidos donde la medición los
  encontró (qillqa/docs/plataforma/rediseno-macos.md §Tercera fase).

- **Las consultas del bot, en «medios.v2»** (2026-11-10; `rikchay/consultas.py`): `buscar(texto, tipo, etiqueta, persona,
  lugar, desde, hasta, solo_oficiales, album, ambito, orden, limite)` y `ultimos(limite, tipo, solo_oficiales)` →
  {total, medios}, con los filtros de la pantalla (`leer_filtros` y `condiciones`); `ficha_medio(id)` con `ruta_liviana`
  (la vista de 1600 px; de un video, su cuadro de portada) y `ruta_original` para adjuntar; `albumes(texto, limite)` →
  {total, albumes} con cuántos medios tiene cada uno; `medios_de_uso(tipo, referencia, limite, ambito)`, lo que se usa en algo
  de otro módulo (con `ambito="prensa"`, solo lo exportado para una pieza de Prensa, sin la foto de la que partió, que
  lleva el mismo uso). Solo lectura, cada una con su sesión. Un filtro mal escrito se rechaza
  con `ValueError` y un mensaje para la persona, en vez de ignorarse como en la pantalla. Lo que la v2 ya ofrecía no cambia.
- **Las fotos oficiales, en el chat** (2026-11-09; el tema «Fotos y videos · Oficiales»): la foto que pasa a «publica»
  (en su ficha, en lote o al entrar ya pública desde la Semana) emite `foto.oficial` por la bandeja, con el sobre de la
  plataforma: entidad `fototeca:foto:N`, {titulo, album, fecha (de la toma), archivo (ruta relativa, la de
  `ruta_original`), nombre, medio}, una vez por foto (clave `fototeca:foto:N:oficial`). Lo que ya era público o está en
  la papelera no se cuenta.
- **El álbum de una actividad sigue su título** (2026-11-09): `medios.v2.renombrar_album(prefijo, nombre)` y el álbum
  «SR-NN · A-NN · título» se busca por «SR-NN · A-NN», lo estable: cambiar el título en la agenda ya no parte el álbum.

### Cambiado

- **Fuera «medios.v1»** (2026-11-12, auditoría de integraciones de Qillqa, pendiente 14): la Mediateca solo ofrece
  «medios.v2»; la v1, con sus modelos, no la pedía nadie.
- **La Mediateca, oscura en los dos modos** (2026-10-27, Edison: «la mediateca y kit de transmisiones por defecto deben
  ser modo oscuro, incluso cuando los demás estén en modo claro»): la pantalla va dentro de `SiempreOscuro` de Tiqsi;
  cada componente toma sus colores de `usarPaleta()` (oscura en la Mediateca, la de la página en el selector que montan
  otros módulos) y los estados y selecciones guardan el nombre del tono (`tono`), no el color del modo. Su `Marco` va
  `oscuro`: también la franja y la barra inferior.

### Añadido

- «Raphi ▸» en el visor y `POST /api/fototeca/{id}/version`: lo convertido entra como versión «Conversión» del original (Raphi R6, 2026-10-27).
- **La subida que no se corta en el celular** (2026-10-22, Edison: «cuando el celular se pone en suspensión deja de subir;
  cuando se sale de la ventana deja de subir y hay que seleccionar de nuevo»): la pantalla no se apaga mientras sube
  (Wake Lock); un envío cortado con la pantalla apagada o sin red espera a que vuelva sin gastar reintentos; y la tanda
  se guarda en el navegador (IndexedDB, hasta 2 GB) y se retoma sola al volver a la Mediateca, sin elegir nada
  (`web/src/componentes/fototeca/colaSubida.ts`).
- **La ficha de los editores trae `tomada_en`** (2026-10-22): la Semana ordena sus fotos por fecha y hora de captura.
- **Su demo pública** (2026-10-21): la receta en `demo/` y `scripts/exportar_demo.py` sobre `tiqsi.demo`; el escáner
  limpio y sus pruebas pasan sobre el árbol de la demo. Sin aplicar ni publicar (con el visto bueno de Edison).
- **Rikchay nace** (2026-10-21, fase 10.3 de Qillqa): la Mediateca sale de Qillqa (commit `8690dee`) con su backend
  (`rikchay/`), sus pruebas, su paquete web `@qillqa/rikchay` y su página sola; las importaciones pasan de
  `app.servicios.fototeca_*` a `rikchay.*`, y su prueba de fronteras exige que no importe nada de Qillqa.
