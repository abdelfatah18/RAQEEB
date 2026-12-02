import { useCallback, useEffect, useMemo, useState } from "react"
import { errMsg } from "../api/client"
import { crud } from "../api/resources"
import { useLang } from "../i18n"
import FormModal from "./FormModal"
import ImportExport from "./ImportExport"
import AiPanel from "./AiPanel"
import Timeline from "./Timeline"
import { Button, Empty, ErrorBox, PageHeader, Pager, Spinner, inputCls, labelOf, useDebounced } from "./ui"

/**
 * Searchable, paginated table + create/edit dialog for any simple resource.
 * columns: [{ key, label, lookup? }]  lookup = name of a related resource whose id is stored in row[key]
 * fields:  see FormModal; a select with optionsFrom: "companies" is filled from that resource.
 * timeline: optional relation name ("contact") to show the activity log inside the edit dialog.
 */
export default function ResourcePage({ resource, title, columns, fields, timeline }) {
  const { t } = useLang()
  const api = useMemo(() => crud(resource), [resource])
  const [rows, setRows] = useState([])
  const [count, setCount] = useState(0)
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState("")
  const q = useDebounced(search)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const [editing, setEditing] = useState(null) // null = closed, {} = new, row = edit
  const [lookups, setLookups] = useState({})

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const d = await api.list({ page, search: q || undefined })
      setRows(d.results)
      setCount(d.count)
      setError("")
    } catch (e) {
      setError(errMsg(e))
    } finally {
      setLoading(false)
    }
  }, [api, page, q])

  useEffect(() => { load() }, [load])
  useEffect(() => { setPage(1) }, [q])

  useEffect(() => {
    const related = [...new Set(fields.filter((f) => f.optionsFrom).map((f) => f.optionsFrom))]
    related.forEach(async (name) => {
      try {
        const d = await crud(name).list({ page_size: 200 })
        setLookups((l) => ({ ...l, [name]: d.results }))
      } catch { /* dropdown stays empty */ }
    })
  }, [fields])

  const resolved = fields.map((f) =>
    f.optionsFrom
      ? { ...f, numeric: true, options: (lookups[f.optionsFrom] || []).map((o) => ({ value: o.id, label: labelOf(o) })) }
      : f
  )

  const cell = (row, col) => {
    const v = row[col.key]
    if (col.lookup) {
      const found = (lookups[col.lookup] || []).find((o) => o.id === v)
      return found ? labelOf(found) : t("common.none")
    }
    return v === "" || v == null ? t("common.none") : String(v)
  }

  const save = async (values) => {
    if (editing.id) await api.update(editing.id, values)
    else await api.create(values)
    setEditing(null)
    load()
  }

  const remove = async () => {
    if (!window.confirm(t("common.confirmDelete"))) return
    try {
      await api.remove(editing.id)
      setEditing(null)
      load()
    } catch (e) {
      setError(errMsg(e))
    }
  }

  return (
    <div>
      <PageHeader title={t(title)}>
        <input className={`${inputCls} !w-56`} placeholder={t("common.search")} value={search} onChange={(e) => setSearch(e.target.value)} />
        <ImportExport resource={resource} onDone={load} />
        <Button onClick={() => setEditing({})}>+ {t("common.add")}</Button>
      </PageHeader>
      <ErrorBox>{error}</ErrorBox>
      <div className="overflow-x-auto rounded-xl bg-white shadow-sm">
        {loading ? (
          <Spinner />
        ) : rows.length === 0 ? (
          <Empty />
        ) : (
          <table className="w-full text-start text-sm">
            <thead className="border-b border-slate-200 text-xs text-slate-500">
              <tr>
                {columns.map((c) => (
                  <th key={c.key} className="px-4 py-3 text-start font-semibold">{t(c.label)}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} onClick={() => setEditing(r)} className="cursor-pointer border-b border-slate-100 hover:bg-slate-50">
                  {columns.map((c) => (
                    <td key={c.key} className="px-4 py-3">{cell(r, c)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      <Pager page={page} count={count} onPage={setPage} />

      {editing && (
        <FormModal
          title={t(editing.id ? "common.edit" : "common.add")}
          fields={resolved}
          initial={editing}
          onSave={save}
          onClose={() => setEditing(null)}
          onDelete={editing.id ? remove : undefined}
          wide={!!timeline && !!editing.id}
        >
          {timeline && editing.id && (
            <>
              <AiPanel kind={timeline} id={editing.id} />
              <Timeline relation={timeline} id={editing.id} />
            </>
          )}
        </FormModal>
      )}
    </div>
  )
}
