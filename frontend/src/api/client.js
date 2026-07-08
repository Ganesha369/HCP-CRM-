import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '',
  headers: { 'Content-Type': 'application/json' },
})

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (!error.response && error.config?.baseURL && !error.config.__retriedSameOrigin) {
      return axios.request({
        ...error.config,
        baseURL: '',
        __retriedSameOrigin: true,
      })
    }

    const detail = error.response?.data?.detail
    const message = typeof detail === 'string'
      ? detail
      : error.response?.data?.message || error.message

    return Promise.reject(new Error(message))
  }
)

export default api
