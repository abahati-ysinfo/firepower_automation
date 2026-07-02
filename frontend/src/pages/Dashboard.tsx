import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Plug, Search, Layers, Terminal } from "lucide-react";
import api from "../api/client";
import StatusBadge from "../components/StatusBadge";
import type { SessionStatus } from "../types";

export default function Dashboard() {
  const navigate = useNavigate();
  const [session, setSession] = useState<SessionStatus | null>(null);

  useEffect(() => {
    api.get("/session/status").then((r) => setSession(r.data));
  }, []);

  const cards = [
    {
      icon: Plug,
      label: "Sessions",
      desc: "Connect to your firewall",
      path: "/sessions",
    },
    {
      icon: Search,
      label: "Discovery",
      desc: "Discover live objects",
      path: "/discovery",
    },
    {
      icon: Layers,
      label: "Phases",
      desc: "Plan and apply config",
      path: "/phases",
    },
    {
      icon: Terminal,
      label: "Workbench",
      desc: "Execute API calls",
      path: "/workbench",
    },
  ];

  return (
    <div>
      <h2 className="text-2xl font-bold mb-6">Dashboard</h2>

      {/* Session status */}
      <div className="bg-gray-900 border border-gray-800 rounded-lg p-4 mb-6">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm text-gray-400 mb-1">Firewall Connection</h3>
            {session?.status === "connected" ? (
              <div>
                <p className="text-lg font-mono">{session.base_url}</p>
                <p className="text-xs text-gray-500">
                  Connected as {session.username} since{" "}
                  {session.connected_at
                    ? new Date(session.connected_at).toLocaleString()
                    : "N/A"}
                </p>
              </div>
            ) : (
              <p className="text-gray-500">Not connected</p>
            )}
          </div>
          <StatusBadge
            status={session?.status || "disconnected"}
            size="md"
          />
        </div>
      </div>

      {/* Quick action cards */}
      <div className="grid grid-cols-2 gap-4">
        {cards.map(({ icon: Icon, label, desc, path }) => (
          <button
            key={path}
            onClick={() => navigate(path)}
            className="bg-gray-900 border border-gray-800 rounded-lg p-5 text-left hover:border-blue-600 hover:bg-gray-800/50 transition-colors group"
          >
            <Icon
              size={24}
              className="text-gray-500 group-hover:text-blue-400 mb-3"
            />
            <h3 className="font-medium mb-1">{label}</h3>
            <p className="text-sm text-gray-500">{desc}</p>
          </button>
        ))}
      </div>
    </div>
  );
}
