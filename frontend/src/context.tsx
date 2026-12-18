import {createContext, useContext} from 'react'
import type {Person, FormValues} from './types'
import {useData} from './hooks'

export interface Field {key: string; label: string; type?: 'text'|'textarea'|'select'|'password'; required?: boolean; maxLength?: number; options?: {value: string; label: string}[]; hint?: string}
export interface FormDefinition {title: string; description?: string; fields: Field[]; initial?: FormValues; onSubmit: (values: FormValues) => Promise<void>}
export interface AppContextType {user: Person; language: string; t: (tr: string, en: string) => string; version: number; refresh: () => void; openForm: (form: FormDefinition) => void; notify: (message: string) => void; developers: Person[]; assignees: Person[]}
export const AppContext = createContext<AppContextType | null>(null)
export function useApp() {const value = useContext(AppContext);if (!value) throw new Error('App context missing');return value}
export function useResource<T>(path: string, enabled = true) {const {version} = useApp();return useData<T>(path, enabled, version)}
