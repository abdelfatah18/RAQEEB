import { useEffect, useRef, useState } from "react"
import { Link, useSearchParams } from "react-router-dom"
import { verifyEmail } from "../api/resources"
import AuthShell from "../components/AuthShell"
import { useLang } from "../i18n"

export default function VerifyEmail() {
  const { t } = useLang()
  const [params] = useSearchParams()
  const [state, setState] = useState("loading") // loading | ok | bad
  const ran = useRef(false) // StrictMode runs effects twice; the link is single-use

  useEffect(() => {
    if (ran.current) return
    ran.current = true
    verifyEmail(params.get("uid") || "", params.get("token") || "")
      .then(() => setState("ok"))
      .catch(() => setState("bad"))
  }, [params])

  return (
    <AuthShell title={t("auth.verifyTitle")}>
      {state === "loading" && <p className="text-sm text-slate-500">{t("common.loading")}</p>}
      {state === "ok" && <p className="text-sm text-emerald-700">{t("auth.verified")}</p>}
      {state === "bad" && <p className="text-sm text-red-700">{t("auth.badLink")}</p>}
      <p className="mt-6 text-center text-sm">
        <Link className="font-semibold text-indigo-600" to="/login">{t("auth.login")}</Link>
      </p>
    </AuthShell>
  )
}
