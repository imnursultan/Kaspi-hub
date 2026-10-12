import { useState } from "react";
import PageHeader from "../components/PageHeader.jsx";
import SearchInput from "../components/SearchInput.jsx";
import DataTable from "../components/DataTable.jsx";
import Badge from "../components/Badge.jsx";
import { orders } from "../data/mock.js";
import { money } from "../utils.js";

const FILTERS = [["all", "Все"], ["new", "Новые"], ["delivered", "Доставлены"], ["returned", "Возвраты"], ["cancelled", "Отмены"]];

export default function Orders() {
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("all");

  const rows = orders.filter(
    (o) =>
      (status === "all" || o.status === status) &&
      (o.code + o.customer + o.items + o.city).toLowerCase().includes(q.toLowerCase())
  );

  return (
    <>
      <PageHeader title="Заказы" subtitle="Возвраты и отмены считаются отдельно от выручки">
        <SearchInput value={q} onChange={setQ} placeholder="Номер, клиент, товар…" />
      </PageHeader>
      <div className="filters">
        {FILTERS.map(([k, l]) => (
          <button key={k} className={`chip ${status === k ? "on" : ""}`} onClick={() => setStatus(k)}>{l}</button>
        ))}
      </div>
      <DataTable
        rows={rows}
        columns={[
          { key: "code", label: "№" },
          { key: "date", label: "Дата" },
          { key: "customer", label: "Клиент" },
          { key: "items", label: "Товар" },
          { key: "sum", label: "Сумма", align: "right", render: (r) => money(r.sum) },
          { key: "status", label: "Статус", render: (r) => <Badge status={r.status} /> },
        ]}
      />
    </>
  );
}
