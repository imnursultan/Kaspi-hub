import PageHeader from "../components/PageHeader.jsx";
import DataTable from "../components/DataTable.jsx";
import Button from "../components/Button.jsx";
import { pricing } from "../data/mock.js";
import { money } from "../utils.js";

const calc = (p) => {
  const profit = p.price - p.cost - p.price * p.commission;
  return { ...p, profit, margin: (profit / p.price) * 100, net: profit - p.ads };
};

export default function Pricing() {
  const rows = pricing.map(calc);

  const exportCsv = () => {
    const head = "SKU;Товар;Цена;Прибыль;Маржа %;Чистая прибыль";
    const body = rows.map((r) => [r.sku, r.name, r.price, Math.round(r.profit), r.margin.toFixed(1), Math.round(r.net)].join(";"));
    const blob = new Blob(["\uFEFF" + [head, ...body].join("\n")], { type: "text/csv" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "pricelist.csv";
    a.click();
  };

  return (
    <>
      <PageHeader title="Прайс-лист" subtitle="Себестоимость, комиссия, прибыль и маржа">
        <Button onClick={exportCsv}>Скачать CSV</Button>
      </PageHeader>
      <DataTable
        rows={rows}
        columns={[
          { key: "name", label: "Товар" },
          { key: "price", label: "Цена", align: "right", render: (r) => money(r.price) },
          { key: "cost", label: "Себестоимость", align: "right", render: (r) => money(r.cost) },
          { key: "profit", label: "Прибыль", align: "right", render: (r) => money(r.profit) },
          { key: "margin", label: "Маржа", align: "right", render: (r) => `${r.margin.toFixed(1)}%` },
          { key: "ads", label: "Реклама", align: "right", render: (r) => money(r.ads) },
          { key: "net", label: "Чистая", align: "right", render: (r) => <b className={r.net < 0 ? "red" : ""}>{money(r.net)}</b> },
        ]}
      />
    </>
  );
}
