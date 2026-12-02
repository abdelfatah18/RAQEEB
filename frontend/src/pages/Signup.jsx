import { useState } from "react"
import { Link, useNavigate } from "react-router-dom"
import { errMsg } from "../api/client"
import { resendVerification } from "../api/resources"
import AuthShell from "../components/AuthShell"
import GoogleButton from "../components/GoogleButton"
import { Button, ErrorBox, Field, inputCls } from "../components/ui"
import { useAuth } from "../context/AuthContext"
import { useLang } from "../i18n"

export default function Signup() {
  const { t, lang } = useLang()
  const { register, googleLogin } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ organization_name: "", username: "", email: "", password: "" })
  const [error, setError] = useState("")
  const [busy, setBusy] = useState(false)
  const [sentTo, setSentTo] = useState("") // set after a successful signup: show "check your inbox"
  const [resent, setResent] = useState(false)
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError("")
    try {
      await register({ ...form, language: lang })
      setSentTo(form.email)
    } catch (err) {
      setError(errMsg(err))
    } finally {
      setBusy(false)
    }
  }

  const google = async (credential) => {
    setError("")
    try {
      await googleLogin(credential, form.organization_name, lang)
      navigate("/")
    } catch (err) {
      setError(errMsg(err))
    }
  }

  const resend = async () => {
    try {
      await resendVerification(sentTo)
      setResent(true)
    } catch (err) {
      setError(errMsg(err))
    }
  }

  if (sentTo) {
    return (
      <AuthShell title={t("auth.checkInbox")}>
        <p className="text-sm leading-7 text-slate-600">{t("auth.sentTo")} <b dir="ltr">{sentTo}</b>. {t("auth.clickLink")}</p>
        <ErrorBox>{error}</ErrorBox>
        <div className="mt-4 text-sm">
          {resent ? <span className="text-emerald-700">{t("auth.resent")}</span> : (
            <button className="font-semibold text-indigo-600 hover:underline" onClick={resend}>{t("auth.resend")}</button>
          )}
        </div>
        <p className="mt-6 text-center text-sm text-slate-500">
          <Link className="font-semibold text-indigo-600" to="/login">{t("auth.login")}</Link>
        </p>
      </AuthShell>
    )
  }

  return (
    <AuthShell title={t("auth.signup")}>
      <form onSubmit={submit} className="space-y-4">
        <ErrorBox>{error}</ErrorBox>
        <Field label={t("auth.orgName")}>
          <input className={inputCls} required value={form.organization_name} onChange={set("organization_name")} />
        </Field>
        <Field label={t("auth.username")}>
          <input className={inputCls} required value={form.username} onChange={set("username")} />
        </Field>
        <Field label={t("auth.email")}>
          <input className={inputCls} type="email" required value={form.email} onChange={set("email")} />
        </Field>
        <Field label={t("auth.password")}>
          <input className={inputCls} type="password" required minLength={8} value={form.password} onChange={set("password")} />
        </Field>
        <Button type="submit" disabled={busy} className="w-full">{t("auth.signup")}</Button>
      </form>
      <GoogleButton onCredential={google} />
      <p className="mt-4 text-center text-sm text-slate-500">
        {t("auth.haveAccount")} <Link className="font-semibold text-indigo-600" to="/login">{t("auth.login")}</Link>
      </p>
    </AuthShell>
  )
}
