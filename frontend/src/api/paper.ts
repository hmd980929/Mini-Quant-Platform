import { http } from './http'
import type {
  PaperManualOrderRequest,
  PaperResetRequest,
  PaperRunRequest,
  PaperSession,
  PaperState,
  PaperStepRequest
} from '../types'

export async function listPaperSessions() {
  const { data } = await http.get<PaperSession[]>('/api/paper/sessions')
  return data
}

export async function resetPaperSession(payload: PaperResetRequest) {
  const { data } = await http.post<{ message: string; session_id: number; state: PaperState }>('/api/paper/reset', payload)
  return data
}

export async function getPaperState(symbol: string) {
  const { data } = await http.get<PaperState>(`/api/paper/state/${symbol}`)
  return data
}

export async function stepPaperSession(payload: PaperStepRequest) {
  const { data } = await http.post('/api/paper/step', payload)
  return data as { message: string; signal?: string; state: PaperState }
}

export async function runPaperSession(payload: PaperRunRequest) {
  const { data } = await http.post('/api/paper/run', payload)
  return data as { message: string; executed_steps: number; last_result: { state: PaperState } }
}

export async function placePaperOrder(payload: PaperManualOrderRequest) {
  const { data } = await http.post('/api/paper/order', payload)
  return data as { message: string; state: PaperState }
}
