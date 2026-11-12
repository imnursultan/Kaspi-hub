# Лаба 3 — UX/UI: Kaspi Hub

## 1. Пользователь и задачи
Продавец на Kaspi. Хочет быстро видеть заказы и выручку, понимать, что заканчивается на складе, считать реальную прибыль и собирать накладные одной кнопкой.

## 2. Страницы (макеты для Figma)
Для каждой страницы нарисовать 2 фрейма: **Desktop 1440** и **Mobile 390**.
1. Главная — 3 карточки-метрики + график по часам
2. Заказы — поиск, фильтры-чипсы, таблица
3. Товары — сетка карточек (3 → 2 → 1 колонка)
4. Склад — таблица со статусами
5. Прайс-лист — таблица прибыли + кнопка «Скачать CSV»
6. Упаковка — список групп + кнопка «Собрать заказы»

## 3. Responsive design
| Ширина | Поведение |
|---|---|
| > 800px | сетка 3 колонки, горизонтальное меню |
| 641–800px | сетка 2 колонки |
| ≤ 640px | 1 колонка, меню-бургер, поиск на всю ширину, таблицы прокручиваются |

Цвета: акцент `#F14635`, фон `#F5F6F8`, карточки белые. Шрифт: системный sans-serif.

## 4. UML (вставьте в mermaid.live → экспорт PNG → в Word)

### Диаграмма вариантов использования (упрощённо)
```mermaid
flowchart LR
  S([Продавец])
  S --> A[Смотреть сводку]
  S --> B[Искать и фильтровать заказы]
  S --> C[Смотреть товары]
  S --> D[Проверять остатки]
  S --> E[Считать прибыль / скачать CSV]
  S --> F[Собрать заказы и накладные]
  F -.-> K[(Kaspi API)]
  A -.-> K
```

### Диаграмма компонентов
```mermaid
classDiagram
  class App
  class Layout
  class Navbar
  class Footer
  class Page
  class DataTable
  class Card
  class Button
  class Badge
  class SearchInput
  App --> Layout
  Layout --> Navbar
  Layout --> Footer
  Layout --> Page : Outlet
  Page <|-- Dashboard
  Page <|-- Orders
  Page <|-- Products
  Page <|-- Stock
  Page <|-- Pricing
  Page <|-- Packing
  Orders --> DataTable
  Orders --> SearchInput
  Orders --> Badge
  Stock --> DataTable
  Pricing --> DataTable
  Pricing --> Button
  Packing --> Card
  Packing --> Button
  Dashboard --> Card
```

### Диаграмма последовательности: сборка заказов
```mermaid
sequenceDiagram
  actor Продавец
  Продавец->>Frontend: Нажать «Собрать заказы»
  Frontend->>server.py: POST /api/waybills
  server.py->>Kaspi API: пометить заказы собранными
  Kaspi API-->>server.py: накладные
  server.py-->>Frontend: единый PDF
  Frontend-->>Продавец: скачать PDF
```
