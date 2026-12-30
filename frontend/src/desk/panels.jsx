export function Table({ heads, rows }) {
  return (
    <div className="scroll" tabIndex={0}>
      <table aria-label={heads.join(", ")}>
        <thead>
          <tr>
            {heads.map((h) => (
              <th scope="col" key={h}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {r.map((v, j) => (
                <td key={j}>{v ?? "—"}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {!rows.length && <p>No records for this view.</p>}
    </div>
  );
}
export function Card({ title, action, children, cl = "" }) {
  return (
    <section className={"box " + cl}>
      <div className="bar">
        <h2>{title}</h2>
        {action}
      </div>
      {children}
    </section>
  );
}
export function Stats({ values }) {
  return (
    <div className="stats">
      {values.map(([title, value, Icon, cl]) => (
        <div key={title}>
          <span className={cl}>
            <Icon size={21} />
          </span>
          <div>
            {title}
            <strong>{value}</strong>
          </div>
        </div>
      ))}
    </div>
  );
}
