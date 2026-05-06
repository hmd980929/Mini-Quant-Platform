import axios from 'axios'

export const http = axios.create({ baseURL: '', timeout: 45000 })

http.interceptors.response.use(
  response => response,
  error => {
    const detail = error?.response?.data?.detail
    const message = Array.isArray(detail)
      ? detail.map((item: any) => item.msg).join('；')
      : detail || error?.message || '请求失败'
    return Promise.reject(new Error(message))
  }
)
