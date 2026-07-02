import { NavLink, Outlet } from "react-router-dom";
import {
  LayoutDashboard,
  Plug,
  Search,
  Layers,
  Terminal,
  FileJson,
  ScrollText,
} from "lucide-react";

const navItems = [
  { to: "/", icon: LayoutDashboard, label: "Dashboard" },
  { to: "/sessions", icon: Plug, label: "Sessions" },
  { to: "/discovery", icon: Search, label: "Discovery" },
  { to: "/phases", icon: Layers, label: "Phases" },
  { to: "/workbench", icon: Terminal, label: "Workbench" },
  { to: "/config", icon: FileJson, label: "Config" },
  { to: "/logs", icon: ScrollText, label: "Logs" },
];

export default function Layout() {
  return (
    <div className="flex h-screen">
      {/* Sidebar */}
      <nav className="w-56 bg-gray-900 border-r border-gray-800 flex flex-col">
        <div className="p-4 border-b border-gray-800">
          <h1 className="text-lg font-bold text-blue-400">FTD FDM</h1>
          <p className="text-xs text-gray-500">Stage Runner v1.0</p>
        </div>
        <div className="flex-1 py-2">
          {navItems.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex items-center gap-3 px-4 py-2.5 text-sm transition-colors ${
                  isActive
                    ? "bg-blue-600/20 text-blue-400 border-r-2 border-blue-400"
                    : "text-gray-400 hover:text-gray-200 hover:bg-gray-800"
                }`
              }
            >
              <Icon size={18} />
              {label}
            </NavLink>
          ))}
        </div>
      </nav>

      {/* Main content */}
      <main className="flex-1 overflow-auto p-6">
        <Outlet />
      </main>
    </div>
  );
}
