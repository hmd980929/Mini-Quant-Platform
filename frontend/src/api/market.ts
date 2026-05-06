import { http } from './http'
import type { MarketFile } from '../types'

export async function uploadMarketFile(symbol: string, file: File) {
  const formData = new FormData()
  formData.append('symbol', symbol)
  formData.append('file', file)
  const { data } = await http.post('/api/market/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
  return data
}

export async function getMarketFiles(): Promise<MarketFile[]> {
  const { data } = await http.get('/api/market/list')
  return data
}

export async function getMarketPreview(symbol: string) {
  const { data } = await http.get(`/api/market/${symbol}/preview?limit=20`)
  return data
}
