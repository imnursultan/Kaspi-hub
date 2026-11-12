import PageHeader from "../components/PageHeader.jsx";
import Card from "../components/Card.jsx";
import Button from "../components/Button.jsx";
import { packingGroups } from "../data/mock.js";

export default function Packing() {
  return (
    <>
      <PageHeader title="Упаковка" subtitle="Накладные одним PDF, одинаковые товары подряд">
        <Button onClick={() => alert("В демо-версии сборка заказов отключена")}>Собрать заказы</Button>
      </PageHeader>
      <Card title="Порядок печати" hint="одинаковые подряд">
        {packingGroups.map((g) => (
          <div key={g.name} className="row">
            <span>{g.name}</span>
            <b>{g.units} шт · {g.orders} зак.</b>
          </div>
        ))}
      </Card>
      <p className="muted small">⚠ В реальной версии кнопка меняет данные в Kaspi: заказы помечаются собранными.</p>
    </>
  );
}
