import { useCallback, useEffect, useState } from "react";
import AiPanel from "../components/AiPanel.jsx";
import Badge from "../components/Badge.jsx";
import Button from "../components/Button.jsx";
import Card from "../components/Card.jsx";
import CardPreview from "../components/CardPreview.jsx";
import PageHeader from "../components/PageHeader.jsx";
import * as api from "../api.js";

const STEPS = ["Ссылка", "Данные", "Превью"];

export default function ImportWB() {
  const [cards, setCards] = useState([]);
  const [counts, setCounts] = useState({});
  const [categories, setCategories] = useState([]);
  const [aiEnabled, setAiEnabled] = useState(false);

  const [step, setStep] = useState(0);
  const [link, setLink] = useState("");
  const [row, setRow] = useState(null);     // строка из базы
  const [draft, setDraft] = useState(null); // редактируемая карточка
  const [suggestion, setSuggestion] = useState(null);

  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const refresh = useCallback(async () => {
    try {
      const [list, cats, ai] = await Promise.all([
        api.listCards(), api.getCategories(), api.aiStatus(),
      ]);
      setCards(list.cards);
      setCounts(list.counts);
      setCategories(cats.categories);
      setAiEnabled(ai.available);
    } catch (e) {
      setError(e.message);
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  const run = async (name, fn) => {
    setBusy(name);
    setError("");
    setNotice("");
    try {
      return await fn();
    } catch (e) {
      setError(e.message);
      return null;
    } finally {
      setBusy("");
    }
  };

  const parse = () =>
    run("parse", async () => {
      const { card } = await api.importFromWb(link);
      setRow(card);
      setDraft(card.card);
      setStep(1);
      setLink("");
      refresh();
    });

  const open = (item) => {
    setRow(item);
    setDraft(item.card);
    setSuggestion(null);
    setStep(1);
  };

  const backToList = () => {
    setRow(null);
    setDraft(null);
    setSuggestion(null);
    setStep(0);
    refresh();
  };

  const save = () =>
    run("save", async () => {
      const { card } = await api.saveCard(row.id, draft);
      setRow(card);
      setDraft(card.card);
      setNotice("Черновик сохранён.");
      return card;
    });

  const toPreview = () =>
    run("save", async () => {
      const { card } = await api.saveCard(row.id, draft);
      setRow(card);
      setDraft(card.card);
      setStep(2);
    });

  const publish = () =>
    run("publish", async () => {
      const { card } = await api.publishCard(row.id);
      setRow(card);
      setNotice("Карточка отправлена на модерацию Kaspi.");
      refresh();
    });

  const remove = (id) =>
    run("delete", async () => {
      await api.deleteCard(id);
      refresh();
    });

  const askAi = (fields, lang) =>
    run("ai", async () => {
      const { suggestion: s } = await api.askAi(row.id, fields, lang);
      setSuggestion(s);
    });

  const applySuggestion = () => {
    if (!suggestion) return;
    setDraft((prev) => {
      const next = { ...prev };
      if (suggestion.name) next.name = suggestion.name;
      if (suggestion.description) next.description = suggestion.description;
      if (suggestion.category_code) {
        next.kaspi_category = suggestion.category_code;
        const found = categories.find((c) => c.code === suggestion.category_code);
        next.kaspi_category_title = found?.title || "";
        next.required_attributes = found?.attributes || next.required_attributes;
      }
      if (suggestion.attributes?.length) {
        const byName = new Map((next.characteristics || []).map((c) => [c.name, c.value]));
        suggestion.attributes.forEach((a) => a.value && byName.set(a.name, a.value));
        next.characteristics = [...byName].map(([name, value]) => ({ name, value }));
      }
      return next;
    });
    setSuggestion(null);
    setNotice("Подсказка применена. Проверьте и сохраните.");
  };

  const field = (key) => (e) => setDraft({ ...draft, [key]: e.target.value });

  const setCategory = (code) => {
    const found = categories.find((c) => c.code === code);
    setDraft({
      ...draft,
      kaspi_category: code,
      kaspi_category_title: found?.title || "",
      required_attributes: found?.attributes || [],
    });
  };

  const setAttribute = (name, value) => {
    const chars = [...(draft.characteristics || [])];
    const at = chars.findIndex((c) => c.name === name);
    if (at >= 0) chars[at] = { name, value };
    else chars.push({ name, value });
    setDraft({ ...draft, characteristics: chars });
  };

  const attributeValue = (name) =>
    (draft.characteristics || []).find((c) => c.name === name)?.value || "";

  const dropImage = (src) =>
    setDraft({ ...draft, images: draft.images.filter((i) => i !== src) });

  const banner = (
    <>
      {error && <p className="banner banner-bad">{error}</p>}
      {notice && <p className="banner banner-ok">{notice}</p>}
    </>
  );

  // ---------- список карточек ----------
  if (step === 0) {
    return (
      <>
        <PageHeader
          title="Копирование карточек"
          subtitle="Ссылка с Wildberries — готовая карточка Kaspi"
        />
        {banner}

        <Card title="Добавить карточку" hint="пока поддерживается Wildberries">
          <div className="field-row">
            <input
              className="input grow"
              value={link}
              placeholder="https://www.wildberries.ru/catalog/221501357/detail.aspx"
              onChange={(e) => setLink(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && link.trim() && parse()}
            />
            <Button onClick={parse} disabled={!link.trim() || busy === "parse"}>
              {busy === "parse" ? "Разбираем…" : "Распарсить"}
            </Button>
          </div>
          <p className="muted small">
            Подготовка карточки занимает 10–15 секунд. Фото, описание и характеристики
            подтянутся автоматически — проверьте их перед публикацией.
          </p>
        </Card>

        <Card title="Мои карточки" hint={`черновиков: ${counts.draft ?? 0}`}>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Название</th><th>Статус</th><th>Обновлена</th><th />
                </tr>
              </thead>
              <tbody>
                {cards.length === 0 && (
                  <tr><td colSpan={4} className="muted">Пока ни одной карточки.</td></tr>
                )}
                {cards.map((item) => (
                  <tr key={item.id}>
                    <td>{item.name}</td>
                    <td><Badge status={item.status} /></td>
                    <td className="muted">{item.updated_at?.slice(0, 16).replace("T", " ")}</td>
                    <td className="r">
                      <Button variant="secondary" onClick={() => open(item)}>Открыть</Button>{" "}
                      <Button variant="secondary" onClick={() => remove(item.id)}>Удалить</Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </>
    );
  }

  // ---------- редактирование и превью ----------
  return (
    <>
      <PageHeader title={draft.name || "Карточка"} subtitle={`Шаг ${step + 1} из 3 · ${STEPS[step]}`}>
        <Button variant="secondary" onClick={backToList}>К списку</Button>
      </PageHeader>
      {banner}

      {row?.card?.kaspi_category_confidence === "low" && step === 1 && (
        <p className="banner banner-warn">
          Категория подобрана приблизительно — проверьте её вручную.
        </p>
      )}
      {row?.card?.kaspi_category_confidence === "none" && step === 1 && (
        <p className="banner banner-warn">
          Категорию Kaspi подобрать не удалось — выберите её сами.
        </p>
      )}

      {step === 1 && (
        <>
          <Card title="Основные данные">
            <label className="field">
              <span className="muted small">Название</span>
              <input className="input grow" value={draft.name || ""} onChange={field("name")} />
            </label>
            <div className="field-row">
              <label className="field">
                <span className="muted small">Бренд</span>
                <input className="input" value={draft.brand || ""} onChange={field("brand")} />
              </label>
              <label className="field">
                <span className="muted small">Артикул WB</span>
                <input className="input" value={draft.article || ""} readOnly />
              </label>
              <label className="field">
                <span className="muted small">Цена на WB</span>
                <input
                  className="input"
                  readOnly
                  value={draft.price_rub ? `${draft.price_rub} ₽` : "—"}
                />
              </label>
              <label className="field">
                <span className="muted small">Цена в Kaspi, ₸</span>
                <input
                  className="input"
                  type="number"
                  min="0"
                  value={draft.price_kzt ?? ""}
                  onChange={(e) =>
                    setDraft({ ...draft, price_kzt: e.target.value ? Number(e.target.value) : null })
                  }
                />
              </label>
            </div>
            <p className="muted small">
              Цену в тенге ставите вы: курс и наценку из рублёвой цены мы не считаем.
            </p>
            <label className="field">
              <span className="muted small">Описание</span>
              <textarea
                className="input grow"
                rows={8}
                value={draft.description || ""}
                onChange={field("description")}
              />
            </label>
          </Card>

          <Card title="ИИ-помощник" hint="перевод, название, описание, категория">
            <AiPanel
              enabled={aiEnabled}
              busy={busy === "ai"}
              suggestion={suggestion}
              onRun={askAi}
              onApply={applySuggestion}
              onDismiss={() => setSuggestion(null)}
            />
          </Card>

          <Card title="Категория и характеристики Kaspi">
            <label className="field">
              <span className="muted small">Категория</span>
              <select
                className="input grow"
                value={draft.kaspi_category || ""}
                onChange={(e) => setCategory(e.target.value)}
              >
                <option value="">— выберите категорию —</option>
                {categories.map((c) => (
                  <option key={c.code} value={c.code}>{c.title}</option>
                ))}
              </select>
            </label>
            <div className="field-row">
              {(draft.required_attributes || []).map((name) => (
                <label className="field" key={name}>
                  <span className="muted small">{name}</span>
                  <input
                    className="input"
                    value={attributeValue(name)}
                    onChange={(e) => setAttribute(name, e.target.value)}
                  />
                </label>
              ))}
            </div>
            {(draft.characteristics || []).length > 0 && (
              <details>
                <summary className="muted small">
                  Все характеристики с WB ({draft.characteristics.length})
                </summary>
                <table>
                  <tbody>
                    {draft.characteristics.map((c) => (
                      <tr key={c.name}>
                        <td className="muted">{c.name}</td>
                        <td>{c.value}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </details>
            )}
          </Card>

          <Card title="Фотографии" hint="первая станет обложкой">
            <div className="thumbs">
              {(draft.images || []).map((src) => (
                <figure key={src} className="thumb">
                  <img src={src} alt="" loading="lazy" />
                  <button type="button" className="thumb-drop" onClick={() => dropImage(src)}>
                    удалить
                  </button>
                </figure>
              ))}
              {(draft.images || []).length === 0 && <p className="muted">Фотографий нет.</p>}
            </div>
          </Card>

          <div className="page-actions">
            <Button variant="secondary" onClick={save} disabled={busy === "save"}>
              Сохранить черновик
            </Button>
            <Button onClick={toPreview} disabled={busy === "save"}>Далее</Button>
          </div>
        </>
      )}

      {step === 2 && (
        <>
          <Card title="Так карточка будет выглядеть в Kaspi">
            <CardPreview card={draft} />
          </Card>
          <div className="page-actions">
            <Button variant="secondary" onClick={() => setStep(1)}>Назад к правке</Button>
            <Button onClick={publish} disabled={busy === "publish"}>
              {busy === "publish" ? "Отправляем…" : "Опубликовать товар"}
            </Button>
          </div>
        </>
      )}
    </>
  );
}
