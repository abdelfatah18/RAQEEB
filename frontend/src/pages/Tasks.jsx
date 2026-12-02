import { useCallback, useEffect, useState } from "react"
import { errMsg } from "../api/client"
import { tasksApi } from "../api/resources"
import { Button, Empty, ErrorBox, PageHeader, Pager, Spinner, inputCls } from "../components/ui"
import { useLang } from "../i18n"

const TABS = [
  { key: "open", params: { done: "false" } },
  { key: "overdue", params: { overdue: "true" } },
  { key: "done", params: { done: "true" } },
]

export default function Tasks() {
  const { t, lang } = useLang()
  const [tab, setTab] = useState("open")
  const [rows, setRows] = useState([])
  const [count, setCount] = useState(0)
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const [title, setTitle] = useState("")
  const [due, setDue] = useState("")

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const params = TABS.find((x) => x.key === tab).params
      const d = await tasksApi.list({ page, ...params })
      setRows(d.results)
      setCount(d.count)
      setError("")
    } catch (e) {
      setError(errMsg(e))
    } finally {
      setLoading(false)
    }
  }, [tab, page])

  useEffect(() => { load() }, [load])
  useEffect(() => { setPage(1) }, [tab])

  const add = async (e) => {
    e.preventDefault()
    if (!title.trim()) return
    try {
      await tasksApi.create({ title, due_date: due ? new Date(due).toISOString() : null })
      setTitle("")
      setDue("")
      load()
    } catch (err) {
      setError(errMsg(err))
    }
  }

  const toggle = async (task) => {
    try {
      await tasksApi.update(task.id, { done: !task.done })
      load()
    } catch (e) {
      setError(errMsg(e))
    }
  }

  const remove = async (task) => {
    try {
      await tasksApi.remove(task.id)
      load()
    } catch (e) {
      setError(errMsg(e))
    }
  }

  const isOverdue = (task) => !task.done && task.due_date && new Date(task.due_date) < new Date()
  const fmt = (iso) =>
    new Date(iso).toLocaleString(lang === "ar" ? "ar-EG" : "en-GB", { dateStyle: "medium", timeStyle: "short" })

  return (
    <div>
      <PageHeader title={t("nav.tasks")} />
      <form onSubmit={add} className="mb-4 flex flex-wrap gap-2 rounded-xl bg-white p-3 shadow-sm">
        <input className={`${inputCls} min-w-56 flex-1`} placeholder={t("tasks.placeholder")} value={title} onChange={(e) => setTitle(e.target.value)} />
        <input className={`${inputCls} !w-56`} type="datetime-local" value={due} onChange={(e) => setDue(e.target.value)} />
        <Button type="submit">+ {t("tasks.new")}</Button>
      </form>

      <div className="mb-3 flex gap-2">
        {TABS.map((x) => (
          <button
            key={x.key}
            onClick={() => setTab(x.key)}
            className={`rounded-full px-4 py-1.5 text-sm font-semibold ${tab === x.key ? "bg-indigo-600 text-white" : "bg-white text-slate-600 hover:bg-slate-100"}`}
          >
            {t(`tasks.${x.key}`)}
          </button>
        ))}
      </div>

      <ErrorBox>{error}</ErrorBox>
      <div className="rounded-xl bg-white shadow-sm">
        {loading ? (
          <Spinner />
        ) : rows.length === 0 ? (
          <Empty />
        ) : (
          <ul>
            {rows.map((task) => (
              <li key={task.id} className="flex items-center gap-3 border-b border-slate-100 px-4 py-3 last:border-0">
                <input type="checkbox" className="h-5 w-5" checked={task.done} onChange={() => toggle(task)} />
                <div className="min-w-0 flex-1">
                  <div className={task.done ? "text-slate-400 line-through" : "font-semibold"}>{task.title}</div>
                  {task.due_date && (
                    <div className={`text-xs ${isOverdue(task) ? "font-semibold text-red-600" : "text-slate-500"}`}>{fmt(task.due_date)}</div>
                  )}
                </div>
                <button className="text-slate-400 hover:text-red-600" onClick={() => remove(task)} aria-label={t("common.delete")}>✕</button>
              </li>
            ))}
          </ul>
        )}
      </div>
      <Pager page={page} count={count} onPage={setPage} />
    </div>
  )
}
