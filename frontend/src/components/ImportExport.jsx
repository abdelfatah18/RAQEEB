import { useState } from "react"
import { errMsg } from "../api/client"
import { downloadFile, importFile } from "../api/resources"
import { useAuth } from "../context/AuthContext"
import { useLang } from "../i18n"
import { Button, ErrorBox, Modal } from "./ui"

/** Import / Export buttons for a resource ("leads" | "contacts" | "companies" | "deals"). */
export default function ImportExport({ resource, onDone }) {
  const { t } = useLang()
  const { user } = useAuth()
  const [open, setOpen] = useState(false)
  const [menu, setMenu] = useState(false)
  const [error, setError] = useState("")

  const exportAs = async (type) => {
    setMenu(false)
    setError("")
    try {
      await downloadFile(`export/${resource}/?type=${type}`, `${resource}.${type}`)
    } catch (e) {
      setError(errMsg(e))
    }
  }

  return (
    <>
      <Button variant="ghost" onClick={() => setOpen(true)}>⇪ {t("io.import")}</Button>
      {user?.role !== "agent" && (
        <div className="relative">
          <Button variant="ghost" onClick={() => setMenu((m) => !m)}>⇩ {t("io.export")}</Button>
          {menu && (
            <div className="absolute end-0 z-20 mt-1 w-40 rounded-lg border border-slate-200 bg-white py-1 shadow-lg">
              <button className="block w-full px-4 py-2 text-start text-sm hover:bg-slate-50" onClick={() => exportAs("csv")}>{t("io.exportCsv")}</button>
              <button className="block w-full px-4 py-2 text-start text-sm hover:bg-slate-50" onClick={() => exportAs("xlsx")}>{t("io.exportXlsx")}</button>
            </div>
          )}
        </div>
      )}
      {error && <span className="basis-full text-sm text-red-600">{error}</span>}
      {open && <ImportModal resource={resource} onClose={() => setOpen(false)} onDone={onDone} />}
    </>
  )
}

function ImportModal({ resource, onClose, onDone }) {
  const { t } = useLang()
  const [file, setFile] = useState(null)
  const [result, setResult] = useState(null)
  const [error, setError] = useState("")
  const [busy, setBusy] = useState(false)
  const [finished, setFinished] = useState(false)

  const run = async (dryRun) => {
    setBusy(true)
    setError("")
    try {
      const r = await importFile(resource, file, dryRun)
      setResult(r)
      if (!dryRun) {
        setFinished(true)
        onDone?.()
      }
    } catch (e) {
      setError(errMsg(e))
    } finally {
      setBusy(false)
    }
  }

  const template = async () => {
    try {
      await downloadFile(`import/${resource}/template/`, `${resource}-template.csv`)
    } catch (e) {
      setError(errMsg(e))
    }
  }

  return (
    <Modal title={t("io.title")} onClose={onClose} wide>
      <p className="mb-3 text-sm text-slate-600">{t("io.hint")}</p>
      <button className="mb-4 text-sm font-semibold text-indigo-600 hover:underline" onClick={template}>{t("io.template")}</button>
      <ErrorBox>{error}</ErrorBox>

      {!finished && (
        <div className="flex flex-wrap items-center gap-3">
          <input
            type="file"
            accept=".csv,.xlsx"
            className="text-sm"
            onChange={(e) => { setFile(e.target.files[0] || null); setResult(null) }}
          />
          <Button variant="ghost" disabled={!file || busy} onClick={() => run(true)}>{t("io.preview")}</Button>
          <Button disabled={!file || busy || !result?.dry_run || result.created === 0} onClick={() => run(false)}>{t("io.confirm")}</Button>
        </div>
      )}
      {(resource === "leads" || resource === "contacts") && <p className="mt-2 text-xs text-slate-400">{t("io.phoneTip")}</p>}

      {result && (
        <div className="mt-5 rounded-lg bg-slate-50 p-4 text-sm">
          {result.dry_run && <p className="mb-2 text-xs text-amber-700">{t("io.previewNote")}</p>}
          <div className="flex flex-wrap gap-6">
            <span>{t("io.total")}: <b>{result.total}</b></span>
            <span className="text-emerald-700">{t(result.dry_run ? "io.created" : "io.createdDone")}: <b>{result.created}</b></span>
            <span>{t("io.skipped")}: <b>{result.skipped}</b></span>
            <span className={result.error_count ? "text-red-600" : ""}>{t("io.errors")}: <b>{result.error_count}</b></span>
          </div>
          {result.errors.length > 0 && (
            <ul className="mt-3 max-h-48 space-y-1 overflow-y-auto text-xs text-red-700">
              {result.errors.map((e, i) => (
                <li key={i}>{t("io.row")} {e.row}: {e.error}</li>
              ))}
            </ul>
          )}
        </div>
      )}
      {finished && (
        <div className="mt-4 flex justify-end">
          <Button onClick={onClose}>OK</Button>
        </div>
      )}
    </Modal>
  )
}
