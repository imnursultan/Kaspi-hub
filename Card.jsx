export default function Card({ title, hint, children, className = "" }) {
  return (
    <section className={`card ${className}`}>
      {title && (
        <h2 className="card-title">
          {title} {hint && <span className="muted">· {hint}</span>}
        </h2>
      )}
      {children}
    </section>
  );
}
