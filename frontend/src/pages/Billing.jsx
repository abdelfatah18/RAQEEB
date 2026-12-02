import { useCallback, useEffect, useState } from "react"
import { useSearchParams } from "react-router-dom"
import { errMsg } from "../api/client"
import { getSubscription, mockConfirm, startCheckout } from "../api/resources"
import { Badge, Button, ErrorBox, Field, Modal, PageHeader, Spinner, inputCls } from "../components/ui"
import { useAuth } from "../context/AuthContext"
import { useLang } from "../i18n"

const LIMIT_KEYS = ["users", "leads", "contacts", "deals", "ai_requests"]
const RANK = { free: 0, pro: 1, business: 2 }

export default function Billing() {
  const { t, money, lang } = useLang()
  const { user, refreshUser } = useAuth()
  const [params] = useSearchParams()
  const [data, setData] = useState(null)
  const [error, setError] = useState("")
  const [choosing, setChoosing] = useState(null) // plan key
  const [phone, setPhone] = useState("")
  const [busy, setBusy] = useState(false)
  const [pendingRef, setPendingRef] = useState(params.get("ref"))
  const isAdmin = user?.role === "admin"

  const load = useCallback(async () => {
    try {
      setData(await getSubscription())
      setError("")
    } catch (e) {
      setError(errMsg(e))
    }
  }, [])

  useEffect(() => { load() }, [load])

  // after returning from the payment page, poll until the webhook has activated the plan
  useEffect(() => {
    if (!pendingRef || !data || data.mock) return
    let tries = 0
    const id = setInterval(async () => {
      tries += 1
      const d = await getSubscription().catch(() => null)
      if (d) setData(d)
      const p = d?.payments.find((x) => x.reference === pendingRef)
      if ((p && p.status !== "pending") || tries >= 20) {
        clearInterval(id)
        setPendingRef(null)
        refreshUser()
      }
    }, 3000)
    return () => clearInterval(id)
  }, [pendingRef, data?.mock, refreshUser]) // eslint-disable-line react-hooks/exhaustive-deps

  const pay = async () => {
    setBusy(true)
    setError("")
    try {
      const r = await startCheckout(choosing, phone)
      if (r.checkout_url) {
        window.location.href = r.checkout_url
        return
      }
      setPendingRef(r.reference) // mock mode
      setChoosing(null)
      load()
    } catch (e) {
      setError(errMsg(e))
    } finally {
      setBusy(false)
    }
  }

  const simulate = async () => {
    try {
      await mockConfirm(pendingRef)
      setPendingRef(null)
      await load()
      refreshUser()
    } catch (e) {
      setError(errMsg(e))
    }
  }

  if (!data) return error ? <ErrorBox>{error}</ErrorBox> : <Spinner />

  const fmtDate = (iso) =>
    new Date(iso).toLocaleDateString(lang === "ar" ? "ar-EG" : "en-GB", { dateStyle: "medium" })

  return (
    <div>
      <PageHeader title={t("nav.billing")} />
      <ErrorBox>{error}</ErrorBox>
      {data.mock && <div className="mb-4 rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800">{t("billing.devMode")}</div>}

      {pendingRef && (
        <div className="mb-4 flex items-center justify-between rounded-lg bg-indigo-50 px-4 py-3 text-sm text-indigo-800">
          <span>{t("billing.waiting")}</span>
          {data.mock && <Button onClick={simulate}>{t("billing.simulate")}</Button>}
        </div>
      )}

      <section className="mb-6 rounded-xl bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-center gap-3">
          <span className="text-sm text-slate-500">{t("billing.currentPlan")}</span>
          <Badge tone="violet">{t(`plan.${data.plan}`)}</Badge>
          {data.plan !== "free" && data.period_end && (
            <span className="text-xs text-slate-500">{t("billing.renews")} {fmtDate(data.period_end)}</span>
          )}
        </div>
        <h3 className="mb-3 mt-5 text-sm font-bold">{t("billing.usage")}</h3>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
          {LIMIT_KEYS.map((k) => {
            const used = data.usage[k]
            const limit = data.limits[k]
            const pct = limit ? Math.min(100, (used / limit) * 100) : 0
            return (
              <div key={k}>
                <div className="mb-1 flex justify-between text-xs">
                  <span>{t(`billing.limit.${k}`)}</span>
                  <span className="font-semibold">{used} / {limit ?? t("billing.unlimited")}</span>
                </div>
                <div className="h-2 rounded bg-slate-100">
                  <div className={`h-2 rounded ${pct >= 90 ? "bg-red-500" : "bg-indigo-500"}`} style={{ width: `${pct}%` }} />
                </div>
              </div>
            )
          })}
        </div>
      </section>

      <div className="grid gap-4 lg:grid-cols-3">
        {data.plans.map((p) => {
          const current = p.key === data.plan
          return (
            <div key={p.key} className={`rounded-xl bg-white p-5 shadow-sm ${current ? "ring-2 ring-indigo-500" : ""}`}>
              <div className="text-lg font-bold">{t(`plan.${p.key}`)}</div>
              <div className="mt-2 text-3xl font-bold text-indigo-600">
                {money(p.price_egp)} <span className="text-xs font-normal text-slate-500">{t("billing.perMonth")}</span>
              </div>
              <ul className="my-4 space-y-1 text-sm text-slate-600">
                {LIMIT_KEYS.map((k) => (
                  <li key={k}>✓ {t(`billing.limit.${k}`)}: {p.limits[k] ?? t("billing.unlimited")}</li>
                ))}
              </ul>
              {p.key === "free" ? null : current ? (
                <Button variant="ghost" className="w-full" disabled={!isAdmin} onClick={() => setChoosing(p.key)}>{t("billing.renew")}</Button>
              ) : (
                <Button className="w-full" disabled={!isAdmin || RANK[p.key] < RANK[data.plan]} onClick={() => setChoosing(p.key)}>
                  {t("billing.upgrade")}
                </Button>
              )}
              {!isAdmin && p.key !== "free" && <p className="mt-2 text-xs text-slate-400">{t("billing.adminOnly")}</p>}
            </div>
          )
        })}
      </div>

      {data.payments.length > 0 && (
        <section className="mt-6 rounded-xl bg-white p-5 shadow-sm">
          <h3 className="mb-3 text-sm font-bold">{t("billing.history")}</h3>
          <table className="w-full text-start text-sm">
            <tbody>
              {data.payments.map((p) => (
                <tr key={p.reference} className="border-b border-slate-100 last:border-0">
                  <td className="py-2">{t(`plan.${p.plan}`)}</td>
                  <td className="py-2">{money(p.amount)}</td>
                  <td className="py-2">{fmtDate(p.created_at)}</td>
                  <td className="py-2">
                    <Badge tone={p.status === "paid" ? "green" : p.status === "failed" ? "red" : "amber"}>
                      {t(`billing.status.${p.status}`)}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}

      {choosing && (
        <Modal title={`${t("plan." + choosing)} - ${money(data.plans.find((p) => p.key === choosing).price_egp)}`} onClose={() => setChoosing(null)}>
          <div className="space-y-4">
            {!data.mock && (
              <Field label={t("billing.phone")}>
                <input className={inputCls} type="tel" placeholder="+2010XXXXXXXX" value={phone} onChange={(e) => setPhone(e.target.value)} />
              </Field>
            )}
            <div className="flex justify-end gap-2">
              <Button variant="ghost" onClick={() => setChoosing(null)}>{t("common.cancel")}</Button>
              <Button disabled={busy || (!data.mock && phone.length < 8)} onClick={pay}>{t("billing.pay")}</Button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  )
}
