import { BrowserRouter, Routes, Route } from "react-router-dom";
import Layout from "./components/Layout";
import Dashboard from "./pages/Dashboard";
import Sessions from "./pages/Sessions";
import Discovery from "./pages/Discovery";
import Phases from "./pages/Phases";
import Workbench from "./pages/Workbench";
import ConfigImport from "./pages/ConfigImport";
import Logs from "./pages/Logs";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/sessions" element={<Sessions />} />
          <Route path="/discovery" element={<Discovery />} />
          <Route path="/phases" element={<Phases />} />
          <Route path="/workbench" element={<Workbench />} />
          <Route path="/config" element={<ConfigImport />} />
          <Route path="/logs" element={<Logs />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
