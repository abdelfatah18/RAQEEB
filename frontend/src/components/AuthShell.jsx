import { useLang } from "../i18n"

export default function AuthShell({ title, children }) {
  const { t, lang, setLang } = useLang()
  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-indigo-700 via-indigo-600 to-violet-600 p-4">
      <div className="w-full max-w-md rounded-2xl bg-white p-8 shadow-2xl">
        <div className="mb-6 flex items-start justify-between">
          <div>
            <div className="text-2xl font-bold text-indigo-700">{t("app.name")}</div>
            <p className="mt-1 text-sm text-slate-500">{t("app.tagline")}</p>
          </div>
          <button className="rounded-lg border border-slate-200 px-3 py-1 text-sm font-semibold" onClick={() => setLang(lang === "ar" ? "en" : "ar")}>
            {lang === "ar" ? "EN" : "عربي"}
          </button>
        </div>
        <h1 className="mb-4 text-xl font-bold">{title}</h1>
        {children}
      </div>
    </div>
  )
}
