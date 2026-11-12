import { useState } from "react";
import Button from "./Button.jsx";

const FIELDS = [
  { key: "name", label: "Название" },
  { key: "description", label: "Описание" },
  { key: "category", label: "Категория" },
  { key: "attributes", label: "Характеристики" },
];

// Панель ИИ-помощника. Подсказка не применяется сама: продавец смотрит
// результат и решает, брать его или нет.
export default function AiPanel({ enabled, busy, suggestion, onRun, onApply, onDismiss }) {
  const [picked, setPicked] = useState(["name", "description"]);
  const [lang, setLang] = useState("русский");

  const toggle = (key) =>
    setPicked((prev) => (prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]));

  if (!enabled) {
    return (
      <p className="muted small">
        ИИ-помощник не настроен на сервере. Карточку можно заполнить вручную.
      </p>
    );
  }

  return (
    <div className="ai-panel">
      <div className="filters">
        {FIELDS.map((f) => (
          <button
            key={f.key}
            type="button"
            className={`chip ${picked.includes(f.key) ? "on" : ""}`}
            aria-pressed={picked.includes(f.key)}
            onClick={() => toggle(f.key)}
          >
            {f.label}
          </button>
        ))}
      </div>

      <div className="field-row">
        <label className="field">
          <span className="muted small">Язык результата</span>
          <select className="input" value={lang} onChange={(e) => setLang(e.target.value)}>
            <option value="русский">Русский</option>
            <option value="казахский">Казахский</option>
          </select>
        </label>
        <Button onClick={() => onRun(picked, lang)} disabled={busy || picked.length === 0}>
          {busy ? "ИИ думает…" : "Дополнить AI"}
        </Button>
      </div>

      {suggestion && (
        <div className="suggestion">
          <h3 className="card-title">Предложение ИИ</h3>
          {suggestion.name && (
            <p><strong>Название:</strong> {suggestion.name}</p>
          )}
          {suggestion.description && (
            <p className="pre-wrap"><strong>Описание:</strong><br />{suggestion.description}</p>
          )}
          {suggestion.category_code && (
            <p><strong>Категория:</strong> {suggestion.category_code}</p>
          )}
          {suggestion.attributes?.length > 0 && (
            <ul>
              {suggestion.attributes.map((a) => (
                <li key={a.name}>{a.name}: {a.value || <span className="muted">—</span>}</li>
              ))}
            </ul>
          )}
          {suggestion.notes && <p className="muted small">Проверьте: {suggestion.notes}</p>}
          <div className="page-actions">
            <Button onClick={onApply}>Применить</Button>
            <Button variant="secondary" onClick={onDismiss}>Отклонить</Button>
          </div>
        </div>
      )}
    </div>
  );
}
