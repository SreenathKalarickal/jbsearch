import { NavLink, Outlet } from "react-router-dom";
import { Briefcase, Globe, CheckSquare } from "lucide-react";

const nav = [
  { to: "/", label: "Resume & Jobs", icon: Briefcase },
  { to: "/workday", label: "Workday Apply", icon: Globe },
  { to: "/tracker", label: "Applied Jobs", icon: CheckSquare },
];

export default function Layout() {
  return (
    <div className="flex min-h-screen">
      {/* Sidebar */}
      <aside className="w-56 shrink-0 bg-gray-900 border-r border-gray-800 flex flex-col">
        <div className="px-6 py-5 border-b border-gray-800">
          <span className="text-xl font-bold text-blue-400">💼 jb-search</span>
        </div>
        <nav className="flex-1 px-3 py-4 space-y-1">
          {nav.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-blue-600 text-white"
                    : "text-gray-400 hover:bg-gray-800 hover:text-white"
                }`
              }
            >
              <Icon size={16} />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="px-4 py-4 text-xs text-gray-600 border-t border-gray-800">
          All LLM inference runs locally via Ollama.
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-y-auto p-8">
        <Outlet />
      </main>
    </div>
  );
}
