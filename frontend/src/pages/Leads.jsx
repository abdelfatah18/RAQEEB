import { useCallback, useEffect, useState } from "react"
import { errMsg } from "../api/client"
import { aiScoreLead, convertLead, leadsApi } from "../api/resources"
import FormModal from "../components/FormModal"
import ImportExport from "../components/ImportExport"
import AiPanel from "../components/AiPanel"
import Timeline from "../components/Timeline"
import { Badge, Button, Empty, ErrorBox, PageHeader, Pager, Spinner, inputCls, statusTone, useDebounced } from "../components/ui"
import { useLang } from "../i18n"

const STATUSES = ["new", "contacted", "qualified", "lost", "converted"]
const SOURCES = ["website", "referral", "social", "ads", "cold", "other"]

export default function Leads() {
  const { t, money, lang } = useLang()
  const [rows, setRows] = useState([])
  const [count, setCount] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState("")
  const q = useDebounced(search)
  const [status, setStatus] = useState("")
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const [info, setInfo] = useState("")
  const [editing, setEditing] = useState(null)

  const fields = [
    { name: "name", label: "f.name", required: true },
    { name: "email", label: "f.email", type: "email" },
    { name: "phone", label: "f.phone", type: "tel" },
    { name: "company_name", label: "f.companyName" },
    { name: "status", label: "f.status", type: "select", required: true, default: "new", options: STATUSES.map((s) => ({ value: s, label: t(`status.${s}`) })) },
    { name: "source", label: "f.source", type: "select", required: true, default: "other", options: SOURCES.map((s) => ({ value: s, label: t(`source.${s}`) })) },
    { name: "estimated_value", label: "f.estimatedValue", type: "number" },
    { name: "notes", label: "f.notes", type: "textarea" },
  ]

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const d = await leadsApi.list({ page, search: q || undefined, status: status || undefined })
      setRows(d.results)
      setCount(d.count)
      setError("")
    } catch (e) {
      setError(errMsg(e))
    } finally {
      setLoading(false)
    }
  }, [page, q, status])

  useEffect(() => { load() }, [load])
  useEffect(() => { setPage(1) }, [q, status])

  const save = async (values) => {
    if (editing.id) await leadsApi.update(editing.id, values)
    else await leadsApi.create(values)
    setEditing(null)
    load()
  }

  const remove = async () => {
    if (!window.confirm(t("common.confirmDelete"))) return
    try {
      await leadsApi.remove(editing.id)
      setEditing(null)
      load()
    } catch (e) {
      setError(errMsg(e))
    }
  }

  const convert = async (lead) => {
    try {
      await convertLead(lead.id)
      setInfo(t("leads.converted"))
      load()
    } catch (e) {
      setError(errMsg(e))
    }
  }

  const score = async (lead) => {
    try {
      await aiScoreLead(lead.id, lang)
      load()
    } catch (e) {
      setError(errMsg(e))
    }
  }

  const quickStatus = async (lead, value) => {
    try {
      await leadsApi.update(lead.id, { status: value })
      load()
    } catch (e) {
      setError(errMsg(e))
    }
  }

  return (
    <div>
      <PageHeader title={t("nav.leads")}>
        <input className={`${inputCls} !w-52`} placeholder={t("common.search")} value={search} onChange={(e) => setSearch(e.target.value)} />
        <select className={`${inputCls} !w-40`} value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">{t("common.all")}</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>{t(`status.${s}`)}</option>
          ))}
        </select>
        <ImportExport resource="leads" onDone={load} />
        <Button onClick={() => setEditing({})}>+ {t("leads.new")}</Button>
      </PageHeader>

      <ErrorBox>{error}</ErrorBox>
      {info && <div className="mb-3 rounded-lg bg-emerald-50 px-3 py-2 text-sm text-emerald-700">{info}</div>}

      <div className="overflow-x-auto rounded-xl bg-white shadow-sm">
        {loading ? (
          <Spinner />
        ) : rows.length === 0 ? (
          <Empty />
        ) : (
          <table className="w-full text-start text-sm">
            <thead className="border-b border-slate-200 text-xs text-slate-500">
              <tr>
                {["f.name", "f.phone", "f.source", "f.estimatedValue", "ai.score", "f.status", "common.actions"].map((h) => (
                  <th key={h} className="px-4 py-3 text-start font-semibold">{t(h)}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((l) => (
                <tr key={l.id} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="cursor-pointer px-4 py-3" onClick={() => setEditing(l)}>
                    <div className="font-semibold">{l.name}</div>
                    <div className="text-xs text-slate-500">{l.company_name || l.email}</div>
                  </td>
                  <td className="px-4 py-3">{l.phone || t("common.none")}</td>
                  <td className="px-4 py-3">{t(`source.${l.source}`)}</td>
                  <td className="px-4 py-3">{money(l.estimated_value)}</td>
                  <td className="px-4 py-3">
                    {l.ai_score == null ? (
                      t("common.none")
                    ) : (
                      <span title={l.ai_score_reason}>
                        <Badge tone={l.ai_score >= 70 ? "green" : l.ai_score >= 40 ? "amber" : "slate"}>{l.ai_score}</Badge>
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    {l.status === "converted" ? (
                      <Badge tone={statusTone.converted}>{t("status.converted")}</Badge>
                    ) : (
                      <select className="rounded border border-slate-200 px-2 py-1 text-xs" value={l.status} onChange={(e) => quickStatus(l, e.target.value)}>
                        {STATUSES.filter((s) => s !== "converted").map((s) => (
                          <option key={s} value={s}>{t(`status.${s}`)}</option>
                        ))}
                      </select>
                    )}
                  </td>
                  <td className="space-x-2 px-4 py-3 rtl:space-x-reverse">
                    <Button variant="subtle" className="!px-2 !py-1" onClick={() => score(l)}>✨ {t("ai.scoreBtn")}</Button>
                    {l.status !== "converted" && (
                      <Button variant="ghost" className="!px-3 !py-1" onClick={() => convert(l)}>{t("leads.convert")}</Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      <Pager page={page} count={count} onPage={setPage} />

      {editing && (
        <FormModal
          title={t(editing.id ? "common.edit" : "leads.new")}
          fields={fields}
          initial={editing}
          onSave={save}
          onClose={() => setEditing(null)}
          onDelete={editing.id ? remove : undefined}
          wide={!!editing.id}
        >
          {editing.id && (
            <>
              <AiPanel kind="lead" id={editing.id} />
              <Timeline relation="lead" id={editing.id} />
            </>
          )}
        </FormModal>
      )}
    </div>
  )
}
