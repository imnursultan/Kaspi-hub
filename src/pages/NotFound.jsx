import { Link } from "react-router-dom";
import PageHeader from "../components/PageHeader.jsx";

export default function NotFound() {
  return (
    <>
      <PageHeader title="404" subtitle="Такой страницы нет" />
      <Link to="/" className="btn btn-primary">На главную</Link>
    </>
  );
}
