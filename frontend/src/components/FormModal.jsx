import { useState } from "react"
import { errMsg } from "../api/client"
import { useLang } from "../i18n"
import { Button, ErrorBox, Field, Modal, inputCls } from "./ui"

/**
 * Generic form dialog.
 * fields: [{ name, label (i18n key), type, required, options: [{value,label}] }]
 * onSave(values) may throw; the error is shown inside the dialog.
 */
export default function FormModal({ title, fields, initial = {}, onSave, onClose, onDelete, children, wide }) {
  const { t } = useLang()
  const [values, setValues] = useState(() => {
    const v = {}
    fields.forEach((f) => { v[f.name] = initial[f.name] ?? (f.default ?? "") })
    return v
  })
  const [error, setError] = useState("")
  const [busy, setBusy] = useState(false)

  const set = (name, val) => setValues((v) => ({ ...v, [name]: val }))

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError("")
    try {
      await onSave(cleanValues(fields, values))
    } catch (err) {
      setError(errMsg(err))
      setBusy(false)
    }
  }

  return (
    <Modal title={title} onClose={onClose} wide={wide}>
      <form onSubmit={submit} className="space-y-3">
        <ErrorBox>{error}</ErrorBox>
        <div className="grid gap-3 sm:grid-cols-2">
          {fields.map((f) => (
            <div key={f.name} className={f.type === "textarea" ? "sm:col-span-2" : ""}>
              <Field label={t(f.label)}>
                {f.type === "select" ? (
                  <select className={inputCls} value={values[f.name] ?? ""} onChange={(e) => set(f.name, e.target.value)} required={f.required}>
                    {!f.required && <option value="">{t("common.none")}</option>}
                    {(f.options || []).map((o) => (
                      <option key={o.value} value={o.value}>{o.label}</option>
                    ))}
                  </select>
                ) : f.type === "textarea" ? (
                  <textarea className={inputCls} rows={3} value={values[f.name] ?? ""} onChange={(e) => set(f.name, e.target.value)} />
                ) : f.type === "checkbox" ? (
                  <input type="checkbox" className="h-4 w-4" checked={!!values[f.name]} onChange={(e) => set(f.name, e.target.checked)} />
                ) : (
                  <input
                    className={inputCls}
                    type={f.type || "text"}
                    required={f.required}
                    value={values[f.name] ?? ""}
                    onChange={(e) => set(f.name, e.target.value)}
                    step={f.type === "number" ? "0.01" : undefined}
                  />
                )}
              </Field>
            </div>
          ))}
        </div>
        <div className="flex items-center justify-between pt-2">
          <div>
            {onDelete && (
              <Button type="button" variant="danger" onClick={onDelete}>{t("common.delete")}</Button>
            )}
          </div>
          <div className="flex gap-2">
            <Button type="button" variant="ghost" onClick={onClose}>{t("common.cancel")}</Button>
            <Button type="submit" disabled={busy}>{t("common.save")}</Button>
          </div>
        </div>
      </form>
      {children}
    </Modal>
  )
}

function cleanValues(fields, values) {
  const out = {}
  fields.forEach((f) => {
    let v = values[f.name]
    if (f.type === "select" || f.type === "date") {
      if (v === "") v = null
      else if (f.numeric) v = Number(v)
    } else if (f.type === "number") {
      v = v === "" ? 0 : Number(v)
    }
    if (f.type === "password" && !v) return // keep existing password on edit
    out[f.name] = v
  })
  return out
}
