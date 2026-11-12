import { Routes, Route } from "react-router-dom";
import Layout from "./layout/Layout.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Orders from "./pages/Orders.jsx";
import Products from "./pages/Products.jsx";
import ImportWB from "./pages/ImportWB.jsx";
import Stock from "./pages/Stock.jsx";
import Pricing from "./pages/Pricing.jsx";
import Packing from "./pages/Packing.jsx";
import NotFound from "./pages/NotFound.jsx";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="orders" element={<Orders />} />
        <Route path="products" element={<Products />} />
        <Route path="import" element={<ImportWB />} />
        <Route path="stock" element={<Stock />} />
        <Route path="pricing" element={<Pricing />} />
        <Route path="packing" element={<Packing />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}
