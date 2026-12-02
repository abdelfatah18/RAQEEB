import { useState } from "react"
import { errMsg } from "../api/client"
import { aiDraft, aiNextStep, aiSummarize, tasksApi } from "../api/resources"
import { useLang } from "../i18n"
import { Button, ErrorBox, inputCls } from "./ui"

/** AI helpers for one record. kind = "lead" | "contact" | "deal". */
export default function AiPanel({ kind, id }) {
  const { t, lang } = useLang()
  const [busy, setBusy] = useState("")
  const [error, setError] = useState("")
  const [summary, setSummary] = useState("")
  const [step, setStep] = useState(null)
  const [draft, setDraft] = useState("")
  const [channel, setChannel] = useState("email")
  const [goal, setGoal] = useState("")
  const [note, setNote] = useState("")

  const run = async (name, fn) => {
    setBusy(name)
    setError("")
    setNote("")
    try {
      await fn()
    } catch (e) {
      setError(errMsg(e))
    } finally {
      setBusy("")
    }
  }

  const createTask = async () => {
    const due = new Date()
    due.setDate(due.getDate() + step.due_in_days)
    await run("task", async () => {
      await tasksApi.create({ title: step.task_title || step.suggestion.slice(0, 80), due_date: due.toISOString(), deal: id })
      setNote(t("ai.taskCreated"))
    })
  }

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(draft)
      setNote(t("ai.copied"))
    } catch { /* clipboard blocked */ }
  }

  return (
    <div className="mt-6 rounded-xl border border-violet-200 bg-violet-50/50 p-4">
      <h3 className="mb-3 text-sm font-bold text-violet-800">✨ {t("ai.title")}</h3>
      <ErrorBox>{error}</ErrorBox>
      {busy && <p className="mb-2 text-xs text-violet-700">{t("ai.working")}</p>}
      {note && <p className="mb-2 text-xs text-emerald-700">{note}</p>}

      <div className="flex flex-wrap gap-2">
        <Button type="button" variant="ghost" disabled={!!busy} onClick={() => run("sum", async () => setSummary((await aiSummarize(kind, id, lang)).summary))}>
          {t("ai.summarize")}
        </Button>
        {kind === "deal" && (
          <Button type="button" variant="ghost" disabled={!!busy} onClick={() => run("step", async () => setStep(await aiNextStep(id, lang)))}>
            {t("ai.nextStep")}
          </Button>
        )}
      </div>

      {summary && <p className="mt-3 whitespace-pre-wrap rounded-lg bg-white p-3 text-sm">{summary}</p>}

      {step && (
        <div className="mt-3 rounded-lg bg-white p-3 text-sm">
          <p>{step.suggestion}</p>
          <Button type="button" className="mt-2" disabled={!!busy} onClick={createTask}>{t("ai.createTask")}</Button>
        </div>
      )}

      <div className="mt-4 flex flex-wrap items-end gap-2">
        <select className={`${inputCls} !w-32`} value={channel} onChange={(e) => setChannel(e.target.value)}>
          <option value="email">{t("ai.channel.email")}</option>
          <option value="whatsapp">{t("ai.channel.whatsapp")}</option>
        </select>
        <input className={`${inputCls} min-w-48 flex-1`} placeholder={t("ai.goalPlaceholder")} value={goal} onChange={(e) => setGoal(e.target.value)} />
        <Button type="button" disabled={!!busy} onClick={() => run("draft", async () => setDraft((await aiDraft(kind, id, channel, goal, lang)).text))}>
          {t("ai.draft")}
        </Button>
      </div>
      {draft && (
        <div className="mt-3">
          <textarea className={inputCls} rows={5} value={draft} onChange={(e) => setDraft(e.target.value)} />
          <Button type="button" variant="ghost" className="mt-2" onClick={copy}>{t("ai.copy")}</Button>
        </div>
      )}
    </div>
  )
}
