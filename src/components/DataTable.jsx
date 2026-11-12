// columns: [{ key, label, align?, render?(row) }]
export default function DataTable({ columns, rows, empty = "Нет данных." }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            {columns.map((c) => (
              <th key={c.key} className={c.align === "right" ? "r" : ""}>{c.label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 && (
            <tr><td colSpan={columns.length} className="muted">{empty}</td></tr>
          )}
          {rows.map((row, i) => (
            <tr key={row.code || row.sku || i}>
              {columns.map((c) => (
                <td key={c.key} className={c.align === "right" ? "r" : ""}>
                  {c.render ? c.render(row) : row[c.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
