import { useCallback, useEffect, useState } from "react"
import { errMsg } from "../api/client"
import { crud, dealsApi, getBoard } from "../api/resources"
import FormModal from "../components/FormModal"
import ImportExport from "../components/ImportExport"
import AiPanel from "../components/AiPanel"
import Timeline from "../components/Timeline"
import { Button, ErrorBox, PageHeader, Spinner, labelOf } from "../components/ui"
import { useLang } from "../i18n"

const STAGES = ["prospecting", "qualification", "proposal", "negotiation", "won", "lost"]
const head = {
  prospecting: "border-slate-400",
  qualification: "border-blue-500",
  proposal: "border-violet-500",
  negotiation: "border-amber-500",
  won: "border-emerald-500",
  lost: "border-red-500",
}

export default function Pipeline() {
  const { t, money } = useLang()
  const [board, setBoard] = useState(null)
  const [error, setError] = useState("")
  const [editing, setEditing] = useState(null)
  const [overStage, setOverStage] = useState(null)
  const [contacts, setContacts] = useState([])
  const [companies, setCompanies] = useState([])

  const load = useCallback(async () => {
    try {
      setBoard(await getBoard())
      setError("")
    } catch (e) {
      setError(errMsg(e))
    }
  }, [])

  useEffect(() => { load() }, [load])

  useEffect(() => {
    crud("contacts").list({ page_size: 200 }).then((d) => setContacts(d.results)).catch(() => {})
    crud("companies").list({ page_size: 200 }).then((d) => setCompanies(d.results)).catch(() => {})
  }, [])

  const contactName = (id) => {
    const c = contacts.find((x) => x.id === id)
    return c ? labelOf(c) : ""
  }

  const move = async (dealId, stage) => {
    const from = board.find((c) => c.deals.some((d) => d.id === dealId))
    if (!from || from.stage === stage) return
    // optimistic update, reload from server afterwards
    const deal = from.deals.find((d) => d.id === dealId)
    setBoard(
      board.map((c) => {
        if (c.stage === from.stage) {
          const deals = c.deals.filter((d) => d.id !== dealId)
          return { ...c, deals, count: deals.length, total_value: Number(c.total_value) - Number(deal.value) }
        }
        if (c.stage === stage) {
          const deals = [{ ...deal, stage }, ...c.deals]
          return { ...c, deals, count: deals.length, total_value: Number(c.total_value) + Number(deal.value) }
        }
        return c
      })
    )
    try {
      await dealsApi.update(dealId, { stage })
    } catch (e) {
      setError(errMsg(e))
    }
    load()
  }

  const fields = [
    { name: "title", label: "f.title", required: true },
    { name: "value", label: "f.value", type: "number" },
    { name: "currency", label: "f.currency", default: "EGP" },
    { name: "stage", label: "f.stage", type: "select", required: true, default: "prospecting", options: STAGES.map((s) => ({ value: s, label: t(`stage.${s}`) })) },
    { name: "contact", label: "f.contact", type: "select", numeric: true, options: contacts.map((c) => ({ value: c.id, label: labelOf(c) })) },
    { name: "company", label: "f.company", type: "select", numeric: true, options: companies.map((c) => ({ value: c.id, label: labelOf(c) })) },
    { name: "expected_close_date", label: "f.expectedClose", type: "date" },
  ]

  const save = async (values) => {
    if (editing.id) await dealsApi.update(editing.id, values)
    else await dealsApi.create(values)
    setEditing(null)
    load()
  }

  const remove = async () => {
    if (!window.confirm(t("common.confirmDelete"))) return
    try {
      await dealsApi.remove(editing.id)
      setEditing(null)
      load()
    } catch (e) {
      setError(errMsg(e))
    }
  }

  if (!board) return error ? <ErrorBox>{error}</ErrorBox> : <Spinner />

  return (
    <div>
      <PageHeader title={t("nav.pipeline")}>
        <ImportExport resource="deals" onDone={load} />
        <Button onClick={() => setEditing({})}>+ {t("pipeline.addDeal")}</Button>
      </PageHeader>
      <p className="mb-3 text-xs text-slate-500">{t("pipeline.dragHint")}</p>
      <ErrorBox>{error}</ErrorBox>

      <div className="flex gap-4 overflow-x-auto pb-4">
        {board.map((col) => (
          <div
            key={col.stage}
            onDragOver={(e) => { e.preventDefault(); setOverStage(col.stage) }}
            onDragLeave={() => setOverStage(null)}
            onDrop={(e) => {
              e.preventDefault()
              setOverStage(null)
              const id = Number(e.dataTransfer.getData("text/plain"))
              if (id) move(id, col.stage)
            }}
            className={`w-72 shrink-0 rounded-xl bg-slate-100 p-3 transition ${overStage === col.stage ? "ring-2 ring-indigo-400" : ""}`}
          >
            <div className={`mb-3 border-b-4 pb-2 ${head[col.stage]}`}>
              <div className="flex items-center justify-between text-sm font-bold">
                <span>{t(`stage.${col.stage}`)}</span>
                <span className="rounded-full bg-white px-2 text-xs">{col.count}</span>
              </div>
              <div className="mt-1 text-xs text-slate-500">{money(col.total_value)}</div>
            </div>
            <div className="min-h-16 space-y-2">
              {col.deals.map((d) => (
                <div
                  key={d.id}
                  draggable
                  onDragStart={(e) => e.dataTransfer.setData("text/plain", String(d.id))}
                  onClick={() => setEditing(d)}
                  className="cursor-grab rounded-lg bg-white p-3 text-sm shadow-sm hover:shadow active:cursor-grabbing"
                >
                  <div className="font-semibold">{d.title}</div>
                  <div className="mt-1 text-emerald-600">{money(d.value, d.currency)}</div>
                  {d.contact && <div className="mt-1 text-xs text-slate-500">{contactName(d.contact)}</div>}
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>

      {editing && (
        <FormModal
          title={t(editing.id ? "common.edit" : "pipeline.addDeal")}
          fields={fields}
          initial={editing}
          onSave={save}
          onClose={() => setEditing(null)}
          onDelete={editing.id ? remove : undefined}
          wide={!!editing.id}
        >
          {editing.id && (
            <>
              <AiPanel kind="deal" id={editing.id} />
              <Timeline relation="deal" id={editing.id} />
            </>
          )}
        </FormModal>
      )}
    </div>
  )
}
