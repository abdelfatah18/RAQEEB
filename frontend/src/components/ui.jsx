import { useEffect, useState } from "react"
import { useLang } from "../i18n"

const btn = {
  primary: "bg-indigo-600 hover:bg-indigo-700 text-white",
  ghost: "bg-white border border-slate-200 hover:bg-slate-50 text-slate-700",
  danger: "bg-red-600 hover:bg-red-700 text-white",
  subtle: "text-slate-500 hover:bg-slate-100",
}

export function Button({ variant = "primary", className = "", ...p }) {
  return (
    <button
      {...p}
      className={`inline-flex items-center justify-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold transition disabled:opacity-50 ${btn[variant]} ${className}`}
    />
  )
}

export const inputCls =
  "w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"

export function Field({ label, children }) {
  return (
    <label className="block">
      <span className="mb-1 block text-xs font-semibold text-slate-600">{label}</span>
      {children}
    </label>
  )
}

export function Modal({ title, onClose, children, wide = false }) {
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose()
    window.addEventListener("keydown", onKey)
    return () => window.removeEventListener("keydown", onKey)
  }, [onClose])
  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-slate-900/50 p-4" onMouseDown={onClose}>
      <div
        className={`mt-10 w-full rounded-2xl bg-white p-6 shadow-xl ${wide ? "max-w-3xl" : "max-w-lg"}`}
        onMouseDown={(e) => e.stopPropagation()}
      >
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-bold">{title}</h2>
          <button onClick={onClose} className="rounded p-1 text-slate-400 hover:bg-slate-100" aria-label="close">✕</button>
        </div>
        {children}
      </div>
    </div>
  )
}

const tones = {
  slate: "bg-slate-100 text-slate-700",
  blue: "bg-blue-100 text-blue-700",
  amber: "bg-amber-100 text-amber-700",
  green: "bg-emerald-100 text-emerald-700",
  red: "bg-red-100 text-red-700",
  violet: "bg-violet-100 text-violet-700",
}
export function Badge({ tone = "slate", children }) {
  return <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold ${tones[tone]}`}>{children}</span>
}

export const statusTone = { new: "blue", contacted: "amber", qualified: "violet", lost: "red", converted: "green" }
export const stageTone = { prospecting: "slate", qualification: "blue", proposal: "violet", negotiation: "amber", won: "green", lost: "red" }

export function Spinner() {
  const { t } = useLang()
  return <p className="py-10 text-center text-sm text-slate-500">{t("common.loading")}</p>
}

export function Empty() {
  const { t } = useLang()
  return <p className="py-10 text-center text-sm text-slate-400">{t("common.empty")}</p>
}

export function ErrorBox({ children }) {
  if (!children) return null
  return <div className="mb-3 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{children}</div>
}

export function PageHeader({ title, children }) {
  return (
    <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
      <h1 className="text-2xl font-bold">{title}</h1>
      <div className="flex flex-wrap items-center gap-2">{children}</div>
    </div>
  )
}

export function Pager({ page, count, pageSize = 20, onPage }) {
  const pages = Math.max(1, Math.ceil(count / pageSize))
  if (pages <= 1) return null
  return (
    <div className="mt-4 flex items-center justify-center gap-3 text-sm">
      <Button variant="ghost" disabled={page <= 1} onClick={() => onPage(page - 1)}>‹</Button>
      <span className="text-slate-600">{page} / {pages}</span>
      <Button variant="ghost" disabled={page >= pages} onClick={() => onPage(page + 1)}>›</Button>
    </div>
  )
}

export function useDebounced(value, ms = 350) {
  const [v, setV] = useState(value)
  useEffect(() => {
    const id = setTimeout(() => setV(value), ms)
    return () => clearTimeout(id)
  }, [value, ms, setV])
  return v
}

export const labelOf = (o) =>
  o.full_name || o.name || o.title || o.username || String(o.id)
