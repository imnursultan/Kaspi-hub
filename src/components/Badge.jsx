const LABELS = {
  new: "Новый", packed: "Собран", delivered: "Доставлен", returned: "Возврат", cancelled: "Отмена",
  ok: "В наличии", low: "Мало", out: "Нет",
  draft: "Черновик", publishing: "Публикуется", published: "Опубликован", error: "Ошибка",
};
const TONES = {
  new: "info", packed: "info", delivered: "ok", returned: "bad", cancelled: "muted",
  ok: "ok", low: "warn", out: "bad",
  draft: "muted", publishing: "info", published: "ok", error: "bad",
};

export default function Badge({ status }) {
  return <span className={`badge badge-${TONES[status] || "muted"}`}>{LABELS[status] || status}</span>;
}
