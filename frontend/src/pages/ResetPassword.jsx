import { useState } from "react"
import { Link, useSearchParams } from "react-router-dom"
import { errMsg } from "../api/client"
import { resetPassword } from "../api/resources"
import AuthShell from "../components/AuthShell"
import { Button, ErrorBox, Field, inputCls } from "../components/ui"
import { useLang } from "../i18n"

export default function ResetPassword() {
  const { t } = useLang()
  const [params] = useSearchParams()
  const [password, setPassword] = useState("")
  const [done, setDone] = useState(false)
  const [error, setError] = useState("")
  const [busy, setBusy] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError("")
    try {
      await resetPassword(params.get("uid") || "", params.get("token") || "", password)
      setDone(true)
    } catch (err) {
      setError(err.response?.data?.code === "invalid_token" ? t("auth.badLink") : errMsg(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthShell title={t("auth.newPassword")}>
      {done ? (
        <p className="text-sm text-emerald-700">{t("auth.passwordChanged")}</p>
      ) : (
        <form onSubmit={submit} className="space-y-4">
          <ErrorBox>{error}</ErrorBox>
          <Field label={t("auth.password")}>
            <input className={inputCls} type="password" required minLength={8} autoFocus value={password} onChange={(e) => setPassword(e.target.value)} />
          </Field>
          <Button type="submit" disabled={busy} className="w-full">{t("common.save")}</Button>
        </form>
      )}
      <p className="mt-6 text-center text-sm">
        <Link className="font-semibold text-indigo-600" to="/login">{t("auth.login")}</Link>
      </p>
    </AuthShell>
  )
}
