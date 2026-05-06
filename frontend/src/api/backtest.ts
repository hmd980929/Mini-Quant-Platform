import { http } from './http'
import type { BacktestRequest, BacktestResult } from '../types'

export async function runBacktest(payload: BacktestRequest): Promise<BacktestResult> {
  const { data } = await http.post('/api/backtest/run', payload)
  return data
}

export async function getBacktestTasks() {
  const { data } = await http.get('/api/backtest/tasks')
  return data
}
