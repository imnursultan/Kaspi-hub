// Обращения к server.py. В dev Vite проксирует /api на localhost:8000.
//
// Магазин (tenant) в бою должен приходить из сессии продавца на сервере.
// Здесь он лежит в localStorage только чтобы прототип работал без входа.
const tenant = () => localStorage.getItem("kaspi-hub-tenant") || "demo";

async function call(path, { method = "GET", body } = {}) {
  const res = await fetch(`/api${path}`, {
    method,
    headers: { "Content-Type": "application/json", "X-Tenant": tenant() },
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  let data = {};
  try {
    data = await res.json();
  } catch {
    // сервер вернул не JSON — покажем общий текст ниже
  }
  if (!res.ok) {
    throw new Error(data.error || "Сервис недоступен. Попробуйте позже.");
  }
  return data;
}

export const listCards = () => call("/cards");
export const importFromWb = (link) => call("/cards/import", { method: "POST", body: { link } });
export const getCard = (id) => call(`/cards/${id}`);
export const saveCard = (id, card) => call(`/cards/${id}`, { method: "PUT", body: { card } });
export const deleteCard = (id) => call(`/cards/${id}`, { method: "DELETE" });
export const publishCard = (id) => call(`/cards/${id}/publish`, { method: "POST" });
export const askAi = (id, fields, lang) =>
  call(`/cards/${id}/ai`, { method: "POST", body: { fields, lang } });
export const getCategories = () => call("/categories");
export const aiStatus = () => call("/ai/status");
