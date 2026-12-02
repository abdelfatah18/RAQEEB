import { useState } from "react"
import { NavLink, Outlet, useNavigate } from "react-router-dom"
import { useAuth } from "../context/AuthContext"
import { useLang } from "../i18n"

const nav = [
  { to: "/", key: "nav.dashboard", icon: "▦", end: true },
  { to: "/leads", key: "nav.leads", icon: "☉" },
  { to: "/pipeline", key: "nav.pipeline", icon: "⇆" },
  { to: "/contacts", key: "nav.contacts", icon: "☺" },
  { to: "/companies", key: "nav.companies", icon: "⌂" },
  { to: "/tasks", key: "nav.tasks", icon: "✓" },
  { to: "/billing", key: "nav.billing", icon: "★" },
  { to: "/team", key: "nav.team", icon: "⚙" },
]

export default function Layout() {
  const { user, logout } = useAuth()
  const { t, lang, setLang } = useLang()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)

  const out = () => {
    logout()
    navigate("/login")
  }

  return (
    <div className="flex min-h-screen">
      {open && <div className="fixed inset-0 z-30 bg-slate-900/40 md:hidden" onClick={() => setOpen(false)} />}
      <aside
        className={`${
          open ? "fixed inset-y-0 start-0 z-40 block" : "hidden"
        } w-64 shrink-0 bg-slate-900 p-4 text-slate-200 md:static md:block`}
      >
        <div className="mb-8 px-2 text-xl font-bold text-white">{t("app.name")}</div>
        <nav className="space-y-1">
          {nav.map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
              end={n.end}
              onClick={() => setOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-semibold transition ${
                  isActive ? "bg-indigo-600 text-white" : "hover:bg-slate-800"
                }`
              }
            >
              <span className="w-5 text-center">{n.icon}</span>
              {t(n.key)}
            </NavLink>
          ))}
        </nav>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3">
          <button className="rounded p-2 text-xl md:hidden" onClick={() => setOpen(true)} aria-label="menu">☰</button>
          <div className="hidden text-sm text-slate-500 md:block">{user?.organization?.name}</div>
          <div className="flex items-center gap-3 text-sm">
            <button
              className="rounded-lg border border-slate-200 px-3 py-1 font-semibold hover:bg-slate-50"
              onClick={() => setLang(lang === "ar" ? "en" : "ar")}
            >
              {lang === "ar" ? "EN" : "عربي"}
            </button>
            <NavLink to="/profile" className="font-semibold hover:text-indigo-600">{user?.username}</NavLink>
            <button className="text-slate-500 hover:text-red-600" onClick={out}>{t("logout")}</button>
          </div>
        </header>
        <main className="flex-1 p-4 md:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
