import { useState } from "react"
import { Link } from "react-router-dom"
import { errMsg } from "../api/client"
import { forgotPassword } from "../api/resources"
import AuthShell from "../components/AuthShell"
import { Button, ErrorBox, Field, inputCls } from "../components/ui"
import { useLang } from "../i18n"

export default function ForgotPassword() {
  const { t } = useLang()
  const [email, setEmail] = useState("")
  const [done, setDone] = useState(false)
  const [error, setError] = useState("")
  const [busy, setBusy] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError("")
    try {
      await forgotPassword(email)
      setDone(true)
    } catch (err) {
      setError(errMsg(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthShell title={t("auth.forgot")}>
      {done ? (
        <p className="text-sm leading-7 text-slate-600">{t("auth.resetSent")}</p>
      ) : (
        <form onSubmit={submit} className="space-y-4">
          <ErrorBox>{error}</ErrorBox>
          <Field label={t("auth.email")}>
            <input className={inputCls} type="email" required autoFocus value={email} onChange={(e) => setEmail(e.target.value)} />
          </Field>
          <Button type="submit" disabled={busy} className="w-full">{t("auth.sendReset")}</Button>
        </form>
      )}
      <p className="mt-6 text-center text-sm">
        <Link className="font-semibold text-indigo-600" to="/login">{t("auth.login")}</Link>
      </p>
    </AuthShell>
  )
}
