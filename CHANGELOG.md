---
tipo: changelog
estado: activo
---
# CHANGELOG — rikchay

## [Unreleased]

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
