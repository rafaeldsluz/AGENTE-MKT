import { BrowserRouter, Routes, Route, NavLink } from "react-router-dom";
import {
  LayoutDashboard, Package, Megaphone, BarChart3,
  Bot, Lightbulb, Palette, ChevronRight
} from "lucide-react";
import Dashboard from "./pages/Dashboard";
import Products from "./pages/Products";
import Campaigns from "./pages/Campaigns";
import Metrics from "./pages/Metrics";
import Agents from "./pages/Agents";
import Insights from "./pages/Insights";
import Creatives from "./pages/Creatives";

const navItems = [
  { to: "/", icon: LayoutDashboard, label: "Dashboard" },
  { to: "/campaigns", icon: Megaphone, label: "Campanhas" },
  { to: "/products", icon: Package, label: "Produtos" },
  { to: "/metrics", icon: BarChart3, label: "Métricas" },
  { to: "/agents", icon: Bot, label: "Agentes" },
  { to: "/insights", icon: Lightbulb, label: "Insights" },
  { to: "/creatives", icon: Palette, label: "Criativos" },
];

function Sidebar() {
  return (
    <aside className="fixed top-0 left-0 h-screen w-56 bg-gray-900 border-r border-gray-800 flex flex-col z-10">
      <div className="px-5 py-6 border-b border-gray-800">
        <div className="flex items-center gap-2">
          <Bot size={24} className="text-brand-500" />
          <div>
            <div className="font-bold text-white text-sm">Agent MKT</div>
            <div className="text-xs text-gray-500">Marketing Autônomo</div>
          </div>
        </div>
      </div>

      <nav className="flex-1 py-4 px-2">
        {navItems.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg mb-1 text-sm transition-colors ${
                isActive
                  ? "bg-brand-600 text-white"
                  : "text-gray-400 hover:text-white hover:bg-gray-800"
              }`
            }
          >
            <Icon size={16} />
            {label}
          </NavLink>
        ))}
      </nav>

      <div className="px-4 py-4 border-t border-gray-800">
        <div className="text-xs text-gray-600">v1.0.0 — Sistema Ativo</div>
      </div>
    </aside>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="flex min-h-screen">
        <Sidebar />
        <main className="ml-56 flex-1 p-8 overflow-y-auto">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/campaigns" element={<Campaigns />} />
            <Route path="/products" element={<Products />} />
            <Route path="/metrics" element={<Metrics />} />
            <Route path="/agents" element={<Agents />} />
            <Route path="/insights" element={<Insights />} />
            <Route path="/creatives" element={<Creatives />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
