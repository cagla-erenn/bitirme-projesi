import {useCallback, useEffect, useRef, useState} from 'react'
import {api} from './api'

export function useData<T>(path: string, enabled = true, version = 0) {
  const [data, setData] = useState<T>()
  const [error, setError] = useState<Error>()
  const [loading, setLoading] = useState(true)
  const [updated, setUpdated] = useState<Date>()
  const [revision, setRevision] = useState(0)
  const refresh = useCallback(() => setRevision(v => v + 1), [])
  const requestId = useRef(0)
  useEffect(() => {
    if (!enabled) {setLoading(false); return}
    let stopped = false
    const controllers = new Set<AbortController>()
    const load = async () => {
      if (document.hidden) return
      const id = ++requestId.current
      const controller = new AbortController();controllers.add(controller)
      try {
        const value = await api<T>(path, {signal: controller.signal})
        if (!stopped && id === requestId.current) {setData(value);setError(undefined);setUpdated(new Date())}
      } catch (e) {
        if (!stopped && id === requestId.current && (e as Error).name !== 'AbortError') setError(e as Error)
      } finally {controllers.delete(controller);if (!stopped) setLoading(false)}
    }
    setLoading(true);setData(undefined);void load()
    const timer = window.setInterval(load, 5000)
    window.addEventListener('focus', load)
    return () => {stopped = true;clearInterval(timer);window.removeEventListener('focus', load);controllers.forEach(c => c.abort())}
  }, [path, enabled, revision, version])
  return {data, error, loading, updated, refresh}
}

export function useRoute() {
  const [route, setRoute] = useState(location.hash.slice(1) || '/')
  useEffect(() => {const change = () => setRoute(location.hash.slice(1) || '/');window.addEventListener('hashchange', change);return () => window.removeEventListener('hashchange', change)}, [])
  return route
}
export function navigate(route: string) {location.hash = route;window.scrollTo(0, 0)}
