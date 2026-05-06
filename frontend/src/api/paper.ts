import { http } from './http'
import type { PaperState } from '../types'

export async function listPaperSessions() {
  const { data } = await http.get('/api/paper/sessions')
  return data
}
export async function resetPaperSession(payload: any) {
  const { data } = await http.post<{ message: string; session_id: number; state: PaperState }>('/api/paper/reset', payload)
  return data
}
export async function getPaperState(symbol: string) {
  const { data } = await http.get<PaperState>(`/api/paper/state/${symbol}`)
  return data
}
export async function stepPaperSession(payload: any) {
  const { data } = await http.post('/api/paper/step', payload)
  return data as { message: string; state: PaperState }
}
export async function runPaperSession(payload: any) {
  const { data } = await http.post('/api/paper/run', payload)
  return data as { message: string; executed_steps: number; last_result: { state: PaperState } }
}
export async function placePaperOrder(payload: any) {
  const { data } = await http.post('/api/paper/order', payload)
  return data as { message: string; state: PaperState }
}
