import { useState } from "react";
import PageHeader from "../components/PageHeader.jsx";
import SearchInput from "../components/SearchInput.jsx";
import Card from "../components/Card.jsx";
import { products } from "../data/mock.js";
import { money } from "../utils.js";

export default function Products() {
  const [q, setQ] = useState("");
  const list = products.filter((p) => (p.name + p.sku + p.category).toLowerCase().includes(q.toLowerCase()));

  return (
    <>
      <PageHeader title="Товары" subtitle="Каталог и продажи за 30 дней">
        <SearchInput value={q} onChange={setQ} placeholder="Название или SKU…" />
      </PageHeader>
      <div className="grid grid-3">
        {list.map((p) => (
          <Card key={p.sku} title={p.name} hint={p.category}>
            <div className="stat-value">{money(p.price)}</div>
            <div className="muted">SKU: {p.sku}</div>
            <div className="muted">Продано: {p.sold} шт</div>
          </Card>
        ))}
        {list.length === 0 && <p className="muted">Ничего не найдено.</p>}
      </div>
    </>
  );
}
