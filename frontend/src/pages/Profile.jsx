import { useState } from "react"
import { errMsg } from "../api/client"
import { updateMe } from "../api/resources"
import { Badge, Button, ErrorBox, Field, PageHeader, inputCls } from "../components/ui"
import { useAuth } from "../context/AuthContext"
import { useLang } from "../i18n"

export default function Profile() {
  const { t, setLang } = useLang()
  const { user, refreshUser } = useAuth()
  const [form, setForm] = useState({
    first_name: user.first_name || "",
    last_name: user.last_name || "",
    language: user.language,
    email_notifications: user.email_notifications,
  })
  const [error, setError] = useState("")
  const [saved, setSaved] = useState(false)

  const save = async (e) => {
    e.preventDefault()
    setError("")
    setSaved(false)
    try {
      await updateMe(form)
      setLang(form.language)
      await refreshUser()
      setSaved(true)
    } catch (err) {
      setError(errMsg(err))
    }
  }

  return (
    <div className="max-w-xl">
      <PageHeader title={t("profile.title")} />
      <form onSubmit={save} className="space-y-4 rounded-xl bg-white p-5 shadow-sm">
        <ErrorBox>{error}</ErrorBox>
        <div className="flex items-center gap-3 text-sm">
          <span dir="ltr" className="font-semibold">{user.email}</span>
          {user.email_verified && <Badge tone="green">{t("profile.emailVerified")}</Badge>}
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label={t("f.firstName")}>
            <input className={inputCls} value={form.first_name} onChange={(e) => setForm({ ...form, first_name: e.target.value })} />
          </Field>
          <Field label={t("f.lastName")}>
            <input className={inputCls} value={form.last_name} onChange={(e) => setForm({ ...form, last_name: e.target.value })} />
          </Field>
        </div>
        <Field label={t("profile.language")}>
          <select className={inputCls} value={form.language} onChange={(e) => setForm({ ...form, language: e.target.value })}>
            <option value="ar">العربية</option>
            <option value="en">English</option>
          </select>
        </Field>
        <label className="flex items-start gap-3 text-sm">
          <input type="checkbox" className="mt-1 h-4 w-4" checked={form.email_notifications} onChange={(e) => setForm({ ...form, email_notifications: e.target.checked })} />
          <span>
            <span className="font-semibold">{t("profile.notifications")}</span>
            <span className="mt-1 block text-xs text-slate-500">{t("profile.notificationsHint")}</span>
          </span>
        </label>
        <div className="flex items-center gap-3">
          <Button type="submit">{t("common.save")}</Button>
          {saved && <span className="text-sm text-emerald-700">{t("profile.saved")}</span>}
        </div>
      </form>
    </div>
  )
}
