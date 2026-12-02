import { useEffect, useState } from "react"
import { errMsg } from "../api/client"
import { getDashboard } from "../api/resources"
import { ErrorBox, PageHeader, Spinner } from "../components/ui"
import { useLang } from "../i18n"

function Stat({ label, value, tone = "text-slate-900" }) {
  return (
    <div className="rounded-xl bg-white p-5 shadow-sm">
      <div className="text-xs font-semibold text-slate-500">{label}</div>
      <div className={`mt-2 text-2xl font-bold ${tone}`}>{value}</div>
    </div>
  )
}

function Bars({ title, rows, labelFn, valueKey = "count", color = "bg-indigo-500" }) {
  const max = Math.max(1, ...rows.map((r) => Number(r[valueKey]) || 0))
  return (
    <div className="rounded-xl bg-white p-5 shadow-sm">
      <h3 className="mb-4 text-sm font-bold">{title}</h3>
      <div className="space-y-3">
        {rows.map((r, i) => (
          <div key={i}>
            <div className="mb-1 flex justify-between text-xs">
              <span>{labelFn(r)}</span>
              <span className="font-semibold">{r.count}</span>
            </div>
            <div className="h-2 rounded bg-slate-100">
              <div className={`h-2 rounded ${color}`} style={{ width: `${((Number(r[valueKey]) || 0) / max) * 100}%` }} />
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export default function Dashboard() {
  const { t, money } = useLang()
  const [d, setD] = useState(null)
  const [error, setError] = useState("")

  useEffect(() => {
    getDashboard().then(setD).catch((e) => setError(errMsg(e)))
  }, [])

  if (error) return <ErrorBox>{error}</ErrorBox>
  if (!d) return <Spinner />

  return (
    <div>
      <PageHeader title={t("nav.dashboard")} />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label={t("dash.revenueMonth")} value={money(d.revenue_won_month)} tone="text-emerald-600" />
        <Stat label={t("dash.pipelineValue")} value={money(d.pipeline_value)} tone="text-indigo-600" />
        <Stat label={t("dash.winRate")} value={`${d.win_rate}%`} />
        <Stat label={t("dash.openDeals")} value={d.open_deals} />
        <Stat label={t("dash.revenueTotal")} value={money(d.revenue_won_total)} />
        <Stat label={t("dash.leadsTotal")} value={d.leads_total} />
        <Stat label={t("dash.contactsTotal")} value={d.contacts_total} />
        <div className="grid grid-cols-2 gap-4">
          <Stat label={t("dash.overdue")} value={d.tasks_overdue} tone={d.tasks_overdue ? "text-red-600" : "text-slate-900"} />
          <Stat label={t("dash.dueToday")} value={d.tasks_due_today} />
        </div>
      </div>
      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <Bars title={t("dash.leadsByStatus")} rows={d.leads_by_status} labelFn={(r) => t(`status.${r.status}`)} />
        <Bars title={t("dash.dealsByStage")} rows={d.deals_by_stage} labelFn={(r) => t(`stage.${r.stage}`)} color="bg-violet-500" />
      </div>
    </div>
  )
}
