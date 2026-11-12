import PageHeader from "../components/PageHeader.jsx";
import StatCard from "../components/StatCard.jsx";
import Card from "../components/Card.jsx";
import { hourly, orders, stock } from "../data/mock.js";
import { money } from "../utils.js";

export default function Dashboard() {
  const today = orders.filter((o) => o.date.startsWith("2026-10-12"));
  const revenue = today.reduce((s, o) => s + o.sum, 0);
  const deficit = stock.filter((s) => s.qty === 0 || s.qty / s.perDay < 5).length;
  const max = Math.max(...hourly);

  return (
    <>
      <PageHeader title="Главная" subtitle="Сводка за сегодня" />
      <div className="grid grid-3">
        <StatCard label="Заказов сегодня" value={today.length} />
        <StatCard label="Выручка" value={money(revenue)} />
        <StatCard label="Позиций в дефиците" value={deficit} note="хватит меньше чем на 5 дней" />
      </div>
      <Card title="Заказы по часам" hint="алматинское время">
        <div className="chart">
          {hourly.map((v, h) => (
            <div key={h} className="bar" title={`${h}:00 — ${v}`}>
              <div className="bar-fill" style={{ height: `${(v / max) * 100}%` }} />
              <span className="small muted">{h % 3 === 0 ? h : ""}</span>
            </div>
          ))}
        </div>
      </Card>
    </>
  );
}
