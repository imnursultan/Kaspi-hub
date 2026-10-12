const LABELS = {
  new: "Новый", packed: "Собран", delivered: "Доставлен", returned: "Возврат", cancelled: "Отмена",
  ok: "В наличии", low: "Мало", out: "Нет",
};
const TONES = {
  new: "info", packed: "info", delivered: "ok", returned: "bad", cancelled: "muted",
  ok: "ok", low: "warn", out: "bad",
};

export default function Badge({ status }) {
  return <span className={`badge badge-${TONES[status] || "muted"}`}>{LABELS[status] || status}</span>;
}
