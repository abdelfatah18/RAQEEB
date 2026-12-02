import { useState } from "react"
import { Link, useNavigate } from "react-router-dom"
import { errMsg } from "../api/client"
import { resendVerification } from "../api/resources"
import AuthShell from "../components/AuthShell"
import GoogleButton from "../components/GoogleButton"
import { Button, ErrorBox, Field, inputCls } from "../components/ui"
import { useAuth } from "../context/AuthContext"
import { useLang } from "../i18n"

export default function Login() {
  const { t, lang } = useLang()
  const { login, googleLogin } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ username: "", password: "" })
  const [error, setError] = useState("")
  const [unverified, setUnverified] = useState(false)
  const [resent, setResent] = useState(false)
  const [resendEmail, setResendEmail] = useState("")
  const [busy, setBusy] = useState(false)

  const fail = (err) => {
    const data = err.response?.data
    if (data?.code === "email_not_verified") {
      setUnverified(true)
      setError(t("auth.notVerified"))
    } else {
      setUnverified(false)
      setError(err.response?.status === 401 ? t("auth.badLogin") : errMsg(err))
    }
    setBusy(false)
  }

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError("")
    setUnverified(false)
    setResent(false)
    try {
      await login(form.username, form.password)
      navigate("/")
    } catch (err) {
      fail(err)
    }
  }

  const google = async (credential) => {
    setError("")
    try {
      await googleLogin(credential, "", lang)
      navigate("/")
    } catch (err) {
      fail(err)
    }
  }

  const resend = async () => {
    if (!resendEmail) return
    try {
      await resendVerification(resendEmail)
      setResent(true)
    } catch (err) {
      setError(errMsg(err))
    }
  }

  return (
    <AuthShell title={t("auth.login")}>
      <form onSubmit={submit} className="space-y-4">
        <ErrorBox>{error}</ErrorBox>
        {unverified && (
          <div className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800">
            {resent ? (
              t("auth.resent")
            ) : (
              <div className="flex gap-2">
                <input className={inputCls} type="email" placeholder={t("auth.email")} value={resendEmail} onChange={(e) => setResendEmail(e.target.value)} />
                <Button type="button" variant="ghost" onClick={resend}>{t("auth.resend")}</Button>
              </div>
            )}
          </div>
        )}
        <Field label={t("auth.username")}>
          <input className={inputCls} required autoFocus value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} />
        </Field>
        <Field label={t("auth.password")}>
          <input className={inputCls} type="password" required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        </Field>
        <div className="text-end text-sm">
          <Link className="text-indigo-600" to="/forgot-password">{t("auth.forgot")}</Link>
        </div>
        <Button type="submit" disabled={busy} className="w-full">{t("auth.login")}</Button>
      </form>
      <GoogleButton onCredential={google} />
      <p className="mt-4 text-center text-sm text-slate-500">
        {t("auth.noAccount")} <Link className="font-semibold text-indigo-600" to="/signup">{t("auth.signup")}</Link>
      </p>
    </AuthShell>
  )
}
