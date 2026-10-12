// Демо-данные. В реальном проекте их отдаёт server.py (см. README).
export const orders = [
  { code: "774120031", date: "2026-10-12 09:14", customer: "Айгерим К.", city: "Алматы", items: "Чехол для iPhone 15", sum: 4900, status: "new" },
  { code: "774120077", date: "2026-10-12 10:02", customer: "Данияр С.", city: "Астана", items: "Кабель USB-C 1 м", sum: 2500, status: "packed" },
  { code: "774119954", date: "2026-10-11 18:45", customer: "Мадина Т.", city: "Шымкент", items: "Защитное стекло", sum: 3200, status: "delivered" },
  { code: "774119802", date: "2026-10-11 15:20", customer: "Ерлан Б.", city: "Алматы", items: "Чехол для iPhone 15", sum: 4900, status: "delivered" },
  { code: "774119511", date: "2026-10-10 12:31", customer: "Алия Н.", city: "Караганда", items: "Кабель USB-C 1 м", sum: 2500, status: "returned" },
  { code: "774119120", date: "2026-10-10 11:05", customer: "Тимур Ж.", city: "Алматы", items: "Зарядка 20W", sum: 6900, status: "delivered" },
  { code: "774118877", date: "2026-10-09 20:12", customer: "Санжар А.", city: "Актау", items: "Защитное стекло", sum: 3200, status: "cancelled" },
];

export const products = [
  { sku: "CASE-15-BLK", name: "Чехол для iPhone 15", category: "Аксессуары", price: 4900, sold: 42 },
  { sku: "CBL-C-1M", name: "Кабель USB-C 1 м", category: "Кабели", price: 2500, sold: 77 },
  { sku: "GLS-15", name: "Защитное стекло", category: "Аксессуары", price: 3200, sold: 58 },
  { sku: "CHG-20W", name: "Зарядка 20W", category: "Зарядки", price: 6900, sold: 25 },
  { sku: "PWR-10K", name: "Powerbank 10000 mAh", category: "Зарядки", price: 11900, sold: 14 },
];

export const stock = [
  { sku: "CASE-15-BLK", name: "Чехол для iPhone 15", qty: 34, perDay: 3.2 },
  { sku: "CBL-C-1M", name: "Кабель USB-C 1 м", qty: 6, perDay: 2.5 },
  { sku: "GLS-15", name: "Защитное стекло", qty: 0, perDay: 1.9 },
  { sku: "CHG-20W", name: "Зарядка 20W", qty: 18, perDay: 0.8 },
  { sku: "PWR-10K", name: "Powerbank 10000 mAh", qty: 9, perDay: 0.5 },
];

export const pricing = [
  { sku: "CASE-15-BLK", name: "Чехол для iPhone 15", price: 4900, cost: 1800, commission: 0.1, ads: 300 },
  { sku: "CBL-C-1M", name: "Кабель USB-C 1 м", price: 2500, cost: 900, commission: 0.1, ads: 150 },
  { sku: "GLS-15", name: "Защитное стекло", price: 3200, cost: 700, commission: 0.1, ads: 200 },
  { sku: "CHG-20W", name: "Зарядка 20W", price: 6900, cost: 3600, commission: 0.1, ads: 400 },
  { sku: "PWR-10K", name: "Powerbank 10000 mAh", price: 11900, cost: 7800, commission: 0.1, ads: 500 },
];

export const hourly = [0, 0, 0, 0, 0, 0, 1, 2, 4, 6, 5, 3, 4, 5, 3, 2, 3, 4, 6, 5, 3, 2, 1, 0];

export const packingGroups = [
  { name: "Чехол для iPhone 15", units: 6, orders: 6 },
  { name: "Кабель USB-C 1 м", units: 5, orders: 4 },
  { name: "Защитное стекло", units: 3, orders: 3 },
];
