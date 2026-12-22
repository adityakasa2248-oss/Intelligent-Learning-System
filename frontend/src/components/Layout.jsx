import { BarChart3, BookOpen, Brain, CheckSquare, FileText, GraduationCap, LogOut, Menu, User, X } from "lucide-react";
import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

export default function Layout({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [mobileOpen, setMobileOpen] = useState(false);

  const navItems =
    user?.role === "teacher"
      ? [
          { to: "/teacher", label: "Dashboard", icon: BarChart3 },
          { to: "/syllabus", label: "Syllabus", icon: GraduationCap },
          { to: "/teacher/questions", label: "Question Bank", icon: CheckSquare },
          { to: "/teacher/reports", label: "Full Reports", icon: FileText },
          { to: "/teacher/evaluation", label: "Simulation", icon: Brain },
        ]
      : user?.role === "student"
      ? [
          { to: "/student", label: "Dashboard", icon: BookOpen },
          { to: "/syllabus", label: "Syllabus", icon: GraduationCap },
          { to: "/student/profile", label: "Profile", icon: User },
        ]
      : [];

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <Link to={user ? (user.role === "teacher" ? "/teacher" : "/student") : "/"} className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-blue-600 to-violet-600 text-white shadow-sm">
              <Brain className="h-5 w-5" />
            </div>
            <div>
              <p className="text-sm font-bold leading-tight text-slate-900">PS-4</p>
              <p className="text-[11px] font-medium leading-tight text-slate-500">
                Intelligent Learning
              </p>
            </div>
          </Link>

          {user && (
            <>
              <nav className="hidden md:flex items-center gap-1">
                {navItems.map(({ to, label, icon: Icon }) => {
                  const active = location.pathname === to;
                  return (
                    <Link
                      key={to}
                      to={to}
                      className={`inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition ${
                        active
                          ? "bg-blue-50 text-blue-700"
                          : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                      }`}
                    >
                      <Icon className="h-4 w-4" />
                      {label}
                    </Link>
                  );
                })}
              </nav>

              <div className="hidden md:flex items-center gap-4">
                <div className="text-right">
                  <p className="text-sm font-semibold text-slate-800">{user.full_name}</p>
                  <p className="text-xs capitalize text-slate-500">{user.role}</p>
                </div>
                <button type="button" onClick={handleLogout} className="btn-secondary py-2 px-3">
                  <LogOut className="h-4 w-4" />
                  Sign out
                </button>
              </div>

              <button
                type="button"
                onClick={() => setMobileOpen((prev) => !prev)}
                className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 md:hidden"
                aria-label="Toggle navigation menu"
              >
                {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
              </button>
            </>
          )}
        </div>

        {user && mobileOpen && (
          <div className="border-t border-slate-200 bg-white px-4 py-3 md:hidden space-y-2">
            {navItems.map(({ to, label, icon: Icon }) => (
              <Link
                key={to}
                to={to}
                onClick={() => setMobileOpen(false)}
                className="flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
              >
                <Icon className="h-4 w-4" />
                {label}
              </Link>
            ))}
            <button
              type="button"
              onClick={handleLogout}
              className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium text-red-600 hover:bg-red-50"
            >
              <LogOut className="h-4 w-4" />
              Sign out
            </button>
          </div>
        )}
      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">{children}</main>

      <footer className="border-t border-slate-200 bg-white py-4">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2 px-4 text-xs text-slate-500 sm:px-6 lg:px-8">
          <span>PS-4 Intelligent Learning System · Adaptive Diagnostic Platform</span>
          <span>BKT · Response Prediction · Expected Information Gain · Misconception Detection</span>
        </div>
      </footer>
    </div>
  );
}
