/**
 * Stub utility helpers.
 * Every stub call logs [STUB] to the console so it is always obvious
 * when the application is running against mock data.
 */

export const stubDelay = (min = 300, max = 800): Promise<void> =>
  new Promise(resolve =>
    setTimeout(resolve, min + Math.random() * (max - min)),
  )

export const log = (method: string, path: string): void => {
  console.log(
    `%c[STUB] ${method} ${path}`,
    'color: #00D1FF; font-family: JetBrains Mono, monospace; font-size: 11px;',
  )
}

const STUB_STATE_PREFIX = 'provenance:stub:'

export function readSharedStubState<T>(name: string, initialValue: T): T {
  const serialized = window.localStorage.getItem(`${STUB_STATE_PREFIX}${name}`)
  if (serialized === null) return initialValue

  try {
    return JSON.parse(serialized) as T
  } catch (error) {
    throw new Error(`Unable to read shared demo data for "${name}"`, { cause: error })
  }
}

export function writeSharedStubState<T>(name: string, value: T): void {
  window.localStorage.setItem(`${STUB_STATE_PREFIX}${name}`, JSON.stringify(value))
}

function openEvidenceFileStore(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = window.indexedDB.open('provenance-demo-files', 1)
    request.onupgradeneeded = () => {
      request.result.createObjectStore('evidence-files')
    }
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error ?? new Error('Unable to open evidence file storage'))
  })
}

export async function saveSharedEvidenceFile(id: string, file: File): Promise<void> {
  const database = await openEvidenceFileStore()
  await new Promise<void>((resolve, reject) => {
    const transaction = database.transaction('evidence-files', 'readwrite')
    transaction.objectStore('evidence-files').put(file, id)
    transaction.oncomplete = () => resolve()
    transaction.onerror = () => reject(transaction.error ?? new Error('Unable to save evidence file'))
    transaction.onabort = () => reject(transaction.error ?? new Error('Evidence file save was aborted'))
  }).finally(() => database.close())
}

export async function readSharedEvidenceFile(id: string): Promise<Blob> {
  const database = await openEvidenceFileStore()
  return new Promise<Blob>((resolve, reject) => {
    const transaction = database.transaction('evidence-files', 'readonly')
    const request = transaction.objectStore('evidence-files').get(id)
    request.onsuccess = () => {
      if (request.result instanceof Blob) {
        resolve(request.result)
      } else {
        reject(new Error('Evidence file is not available in this browser'))
      }
    }
    request.onerror = () => reject(request.error ?? new Error('Unable to read evidence file'))
    transaction.oncomplete = () => database.close()
    transaction.onerror = () => database.close()
    transaction.onabort = () => database.close()
  })
}
