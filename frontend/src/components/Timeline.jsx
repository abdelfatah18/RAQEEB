import { useCallback, useEffect, useState } from "react"
import { errMsg } from "../api/client"
import { notesApi } from "../api/resources"
import { useLang } from "../i18n"
import { Badge, Button, ErrorBox, inputCls } from "./ui"

/** Activity log (notes, calls, meetings) for one record: relation = "lead" | "contact" | "deal". */
export default function Timeline({ relation, id }) {
  const { t, lang } = useLang()
  const [items, setItems] = useState([])
  const [kind, setKind] = useState("note")
  const [body, setBody] = useState("")
  const [error, setError] = useState("")

  const load = useCallback(async () => {
    try {
      const d = await notesApi.list({ [relation]: id, page_size: 100 })
      setItems(d.results)
    } catch (e) {
      setError(errMsg(e))
    }
  }, [relation, id])

  useEffect(() => { load() }, [load])

  const add = async () => {
    if (!body.trim()) return
    try {
      await notesApi.create({ [relation]: id, kind, body })
      setBody("")
      load()
    } catch (e) {
      setError(errMsg(e))
    }
  }

  const when = (iso) =>
    new Date(iso).toLocaleString(lang === "ar" ? "ar-EG" : "en-GB", { dateStyle: "medium", timeStyle: "short" })

  return (
    <div className="mt-6 border-t border-slate-200 pt-4">
      <h3 className="mb-3 text-sm font-bold">{t("timeline.title")}</h3>
      <ErrorBox>{error}</ErrorBox>
      <div className="mb-3 flex gap-2">
        <select className={`${inputCls} !w-32`} value={kind} onChange={(e) => setKind(e.target.value)}>
          {["note", "call", "meeting", "email"].map((k) => (
            <option key={k} value={k}>{t(`kind.${k}`)}</option>
          ))}
        </select>
        <input className={inputCls} placeholder={t("timeline.placeholder")} value={body} onChange={(e) => setBody(e.target.value)} onKeyDown={(e) => e.key === "Enter" && add()} />
        <Button type="button" onClick={add}>{t("common.add")}</Button>
      </div>
      <ul className="space-y-2">
        {items.map((n) => (
          <li key={n.id} className="rounded-lg bg-slate-50 p-3 text-sm">
            <div className="mb-1 flex items-center gap-2 text-xs text-slate-500">
              <Badge tone="blue">{t(`kind.${n.kind}`)}</Badge>
              <span>{n.author}</span>
              <span>{when(n.created_at)}</span>
            </div>
            <p className="whitespace-pre-wrap">{n.body}</p>
          </li>
        ))}
      </ul>
    </div>
  )
}
