export const fmt = (n) => new Intl.NumberFormat("ru-RU").format(Math.round(n));
export const money = (n) => `${fmt(n)} ₸`;
