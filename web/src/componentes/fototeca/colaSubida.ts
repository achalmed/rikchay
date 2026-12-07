/**
 * La COLA DE SUBIDA que sobrevive al celular (2026-10-22, Edison: «subir fotos a la Mediateca desde el celular es
 * tedioso: cuando el celular se suspende deja de subir, cuando se sale de la ventana deja de subir y hay que volver a
 * elegir las fotos; no debería interrumpirse, ni en el celular ni en la laptop ni en la tablet»).
 *
 * Lo que falta subir se guarda en el navegador (IndexedDB: los archivos mismos, no solo sus nombres) y sale de ahí
 * apenas el servidor lo confirma. Si la pestaña se cierra, se recarga o el sistema la descarta, al volver a la
 * Mediateca la subida se retoma sola desde lo que quedaba, sin elegir nada. Solo se guarda si cabe (`CUPO`, y lo que el
 * navegador dice que queda libre): sin sitio, la subida sigue igual que antes y lo ya subido no se repite al volver a
 * elegir las mismas fotos.
 */
const BASE = 'qillqa-mediateca-subidas'
const ALMACEN = 'archivos'
const CUPO = 2 * 1024 ** 3   // 2 GB por tanda guardada

export interface Pendiente {
  clave: string
  lote: string
  orden: number
  archivo: File
  /** Adónde va: álbum o semana y actividad (lo que viaja en el formulario). */
  extra: Record<string, string>
}

function abrir(): Promise<IDBDatabase> {
  return new Promise((resolver, rechazar) => {
    const pedido = indexedDB.open(BASE, 1)
    pedido.onupgradeneeded = () => {
      const db = pedido.result
      if (!db.objectStoreNames.contains(ALMACEN)) db.createObjectStore(ALMACEN, { keyPath: 'clave' })
    }
    pedido.onsuccess = () => resolver(pedido.result)
    pedido.onerror = () => rechazar(pedido.error)
  })
}

async function conAlmacen<T>(modo: IDBTransactionMode, hacer: (a: IDBObjectStore) => IDBRequest<T> | void): Promise<T | undefined> {
  const db = await abrir()
  try {
    return await new Promise<T | undefined>((resolver, rechazar) => {
      const tx = db.transaction(ALMACEN, modo)
      const pedido = hacer(tx.objectStore(ALMACEN))
      tx.oncomplete = () => resolver(pedido ? pedido.result : undefined)
      tx.onerror = () => rechazar(tx.error)
      tx.onabort = () => rechazar(tx.error)
    })
  } finally {
    db.close()
  }
}

/** La clave de un archivo dentro de su tanda. */
export const claveDe = (lote: string, a: File) => `${lote}|${a.name}|${a.size}|${a.lastModified}`

/** Guarda la tanda si cabe; devuelve si quedó guardada (sin IndexedDB o sin sitio: false, y la subida sigue igual). */
export async function guardar(lote: string, archivos: File[], extra: Record<string, string>): Promise<boolean> {
  if (typeof indexedDB === 'undefined' || !archivos.length) return false
  const total = archivos.reduce((s, a) => s + a.size, 0)
  try {
    const est = await navigator.storage?.estimate?.()
    const libre = est?.quota != null && est.usage != null ? est.quota - est.usage : Infinity
    if (total > CUPO || total > libre * 0.8) return false
    void navigator.storage?.persist?.()
    await conAlmacen('readwrite', (a) => {
      archivos.forEach((archivo, orden) => a.put({ clave: claveDe(lote, archivo), lote, orden, archivo, extra } satisfies Pendiente))
    })
    return true
  } catch {
    return false
  }
}

/** Saca un archivo ya resuelto (subido, ya estaba o rechazado sin remedio). */
export async function quitar(lote: string, archivo: File): Promise<void> {
  if (typeof indexedDB === 'undefined') return
  try {
    await conAlmacen('readwrite', (a) => { a.delete(claveDe(lote, archivo)) })
  } catch { /* sin almacenamiento: nada que quitar */ }
}

/** Lo que quedó sin subir, por tanda y en su orden. */
export async function pendientes(): Promise<{ lote: string; extra: Record<string, string>; archivos: File[] }[]> {
  if (typeof indexedDB === 'undefined') return []
  try {
    const todos = ((await conAlmacen<Pendiente[]>('readonly', (a) => a.getAll())) ?? []).filter((p) => p.archivo instanceof Blob)
    const porLote = new Map<string, Pendiente[]>()
    for (const p of todos) porLote.set(p.lote, [...(porLote.get(p.lote) ?? []), p])
    return [...porLote.values()].map((l) => {
      l.sort((x, y) => x.orden - y.orden)
      return { lote: l[0].lote, extra: l[0].extra, archivos: l.map((p) => p.archivo) }
    })
  } catch {
    return []
  }
}

/** Mantiene la pantalla encendida mientras se sube (Wake Lock; si el navegador no lo tiene, nada). Devuelve con qué
 *  soltarla. Al volver a la pestaña se vuelve a pedir: el sistema la suelta al ocultarla. */
export function mantenerDespierto(): () => void {
  type Candado = { release: () => Promise<void> }
  const wl = (navigator as unknown as { wakeLock?: { request: (t: 'screen') => Promise<Candado> } }).wakeLock
  if (!wl) return () => {}
  let candado: Candado | null = null
  let activo = true
  const pedir = () => { if (activo && document.visibilityState === 'visible') wl.request('screen').then((c) => { candado = c }).catch(() => {}) }
  const alVolver = () => pedir()
  document.addEventListener('visibilitychange', alVolver)
  pedir()
  return () => {
    activo = false
    document.removeEventListener('visibilitychange', alVolver)
    void candado?.release().catch(() => {})
  }
}

/** Espera a que la pestaña esté a la vista y haya red (lo que corta una subida en el celular). */
export function esperarActiva(): Promise<void> {
  return new Promise((resolver) => {
    const lista = () => document.visibilityState === 'visible' && navigator.onLine
    if (lista()) return resolver()
    const revisar = () => {
      if (!lista()) return
      document.removeEventListener('visibilitychange', revisar)
      window.removeEventListener('online', revisar)
      resolver()
    }
    document.addEventListener('visibilitychange', revisar)
    window.addEventListener('online', revisar)
  })
}
