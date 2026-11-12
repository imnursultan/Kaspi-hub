import { useState } from "react";
import { money } from "../utils.js";

// Как карточка будет выглядеть в Kaspi. Последний шаг перед публикацией.
export default function CardPreview({ card }) {
  const chars = card.characteristics || [];
  // Фото живут на CDN маркетплейса и иногда не отдаются — показываем заглушку,
  // а не сломанную картинку.
  const [coverBroken, setCoverBroken] = useState(false);
  const cover = coverBroken ? null : card.images?.[0];
  return (
    <div className="preview">
      <div className="preview-media">
        {cover ? (
          <img src={cover} alt={card.name} loading="lazy" onError={() => setCoverBroken(true)} />
        ) : (
          <div className="preview-empty muted">Фото недоступно</div>
        )}
        <div className="thumbs">
          {(card.images || []).slice(1, 6).map((src) => (
            <img key={src} src={src} alt="" loading="lazy" />
          ))}
        </div>
      </div>

      <div className="preview-body">
        <h3>{card.name}</h3>
        <div className="stat-value">
          {card.price_kzt ? money(card.price_kzt) : <span className="muted">Цена не указана</span>}
        </div>
        <p className="muted small">
          {card.brand && <>Бренд: {card.brand} · </>}
          Категория: {card.kaspi_category_title || card.kaspi_category || "не выбрана"}
        </p>

        {chars.length > 0 && (
          <table>
            <tbody>
              {chars.slice(0, 12).map((c) => (
                <tr key={c.name}>
                  <td className="muted">{c.name}</td>
                  <td>{c.value}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        {card.description && <p className="pre-wrap">{card.description}</p>}
      </div>
    </div>
  );
}
