// Runs before every Vitest test file (see vitest.config.ts).
//
// Node 25 has its own localStorage, which is an empty object without methods unless Node is
// started with --localstorage-file, and it hides the working localStorage that jsdom
// provides. Tests that save a login session or a setting then fail with
// "localStorage.clear is not a function". Replace any such storage with a simple
// in-memory one, so tests behave the same on every Node version.

function memoryStorage(): Storage {
  const data = new Map<string, string>()
  return {
    get length() {
      return data.size
    },
    clear: () => data.clear(),
    getItem: (key) => data.get(key) ?? null,
    key: (index) => [...data.keys()][index] ?? null,
    removeItem: (key) => void data.delete(key),
    setItem: (key, value) => void data.set(key, String(value)),
  }
}

for (const name of ['localStorage', 'sessionStorage'] as const) {
  if (typeof globalThis[name]?.clear !== 'function') {
    const storage = memoryStorage()
    Object.defineProperty(globalThis, name, { value: storage, configurable: true, writable: true })
    if (typeof window !== 'undefined') {
      Object.defineProperty(window, name, { value: storage, configurable: true, writable: true })
    }
  }
}
