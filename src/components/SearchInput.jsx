export default function SearchInput({ value, onChange, placeholder = "Поиск…" }) {
  return (
    <input
      className="input"
      type="search"
      value={value}
      placeholder={placeholder}
      onChange={(e) => onChange(e.target.value)}
    />
  );
}
