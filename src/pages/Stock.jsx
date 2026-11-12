import PageHeader from "../components/PageHeader.jsx";
import DataTable from "../components/DataTable.jsx";
import Badge from "../components/Badge.jsx";
import Button from "../components/Button.jsx";
import { stock } from "../data/mock.js";

const state = (s) => (s.qty === 0 ? "out" : s.qty / s.perDay < 5 ? "low" : "ok");

export default function Stock() {
  return (
    <>
      <PageHeader title="Склад" subtitle="Остатки из ACTIVE.xlsx и скорость продаж">
        <Button variant="secondary" onClick={() => alert("В демо-версии загрузка файла отключена")}>
          Загрузить ACTIVE.xlsx
        </Button>
      </PageHeader>
      <DataTable
        rows={stock}
        columns={[
          { key: "name", label: "Товар" },
          { key: "sku", label: "SKU" },
          { key: "qty", label: "Остаток, шт", align: "right" },
          { key: "perDay", label: "Продаж/день", align: "right" },
          { key: "days", label: "Хватит, дней", align: "right", render: (r) => (r.qty ? Math.floor(r.qty / r.perDay) : 0) },
          { key: "state", label: "Статус", render: (r) => <Badge status={state(r)} /> },
        ]}
      />
    </>
  );
}
