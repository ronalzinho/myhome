import { createContext, useContext } from 'react'

export const SavedContext = createContext(null)

export function useSaved() {
  return useContext(SavedContext)
}
