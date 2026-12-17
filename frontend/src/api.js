export async function api(path, method = "GET", data) {
  const headers = {}
  if (sessionStorage.token) headers.Authorization = "Bearer " + sessionStorage.token
  const form = data instanceof URLSearchParams || data instanceof FormData
  if (data && !form) headers["Content-Type"] = "application/json"
  const res = await fetch("/api/" + path, {
    method, headers, body: form ? data : JSON.stringify(data)
  })
  if (res.status === 204) return
  const result = await res.json()
  if (res.ok) return result
  if (res.status === 401) sessionStorage.removeItem("token")
  throw Error(typeof result.detail === "string" ? result.detail : "Проверьте поля и формат ссылки")
}

export async function login(username, password) {
  const data = await api("token", "POST", new URLSearchParams({username, password}))
  sessionStorage.token = data.access_token
}
