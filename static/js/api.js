const BASE = "/api/v1";

let token = sessionStorage.getItem("token");
let onUnauthorized = () => {};

export function setToken(value) {
  token = value;
  if (value) sessionStorage.setItem("token", value);
  else sessionStorage.removeItem("token");
}

export function getToken() {
  return token;
}

export function setUnauthorizedHandler(fn) {
  onUnauthorized = fn;
}

async function request(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...options.headers };
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(BASE + path, { ...options, headers });

  if (response.status === 401) {
    setToken(null);
    onUnauthorized();
    throw new Error("Сессия истекла. Войдите заново.");
  }

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.error?.message || `Не получилось: ошибка ${response.status}`);
  }

  return response.status === 204 ? null : response.json();
}

const get = (path) => request(path);
const post = (path, body) => request(path, { method: "POST", body: JSON.stringify(body) });
const patch = (path, body) => request(path, { method: "PATCH", body: JSON.stringify(body) });
const remove = (path) => request(path, { method: "DELETE" });

/* ---------- авторизация ---------- */

export async function register(email, password) {
  await post("/auth/register", { email, password });
}

export async function login(email, password) {
  const response = await fetch(`${BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ username: email, password }),
  });

  if (!response.ok) throw new Error("Почта или пароль не подходят.");

  const data = await response.json();
  setToken(data.access_token);
  return data;
}

export const me = () => get("/auth/me");

/* ---------- задачи ---------- */

export function listTasks(params = {}) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== null && value !== undefined && value !== "") query.set(key, value);
  }
  const suffix = query.toString() ? `?${query}` : "";
  return get(`/tasks${suffix}`);
}

export const createTask = (payload) => post("/tasks", payload);
export const updateTask = (id, payload) => patch(`/tasks/${id}`, payload);
export const deleteTask = (id) => remove(`/tasks/${id}`);
export const taskStats = () => get("/tasks/stats");

/* ---------- категории ---------- */

export const listCategories = () => get("/categories");
export const createCategory = (name) => post("/categories", { name });
export const deleteCategory = (id) => remove(`/categories/${id}`);

/* ---------- повторения ---------- */

export const listRules = () => get("/recurring");
export const createRule = (payload) => post("/recurring", payload);
export const deleteRule = (id) => remove(`/recurring/${id}`);
