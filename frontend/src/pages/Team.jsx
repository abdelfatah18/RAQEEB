import { useCallback, useEffect, useState } from "react"
import { errMsg } from "../api/client"
import { getOrganization, teamApi, updateOrganization } from "../api/resources"
import FormModal from "../components/FormModal"
import { Badge, Button, ErrorBox, Field, PageHeader, Spinner, inputCls } from "../components/ui"
import { useAuth } from "../context/AuthContext"
import { useLang } from "../i18n"

const ROLES = ["admin", "manager", "agent"]

export default function Team() {
  const { t } = useLang()
  const { user, refreshUser } = useAuth()
  const [members, setMembers] = useState([])
  const [org, setOrg] = useState(null)
  const [orgName, setOrgName] = useState("")
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const [editing, setEditing] = useState(null)

  const load = useCallback(async () => {
    try {
      const [m, o] = await Promise.all([teamApi.list({ page_size: 200 }), getOrganization()])
      setMembers(m.results)
      setOrg(o)
      setOrgName(o.name)
      setError("")
    } catch (e) {
      setError(errMsg(e))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (user?.role === "admin") load()
    else setLoading(false)
  }, [user, load])

  if (user?.role !== "admin") return <ErrorBox>{t("team.adminOnly")}</ErrorBox>
  if (loading) return <Spinner />

  const fields = [
    { name: "username", label: "auth.username", required: true },
    { name: "email", label: "auth.email", type: "email", required: true },
    { name: "first_name", label: "f.firstName" },
    { name: "last_name", label: "f.lastName" },
    { name: "role", label: "f.role", type: "select", required: true, default: "agent", options: ROLES.map((r) => ({ value: r, label: t(`role.${r}`) })) },
    ...(editing?.id ? [] : [{ name: "password", label: "auth.password", type: "password", required: true }]),
  ]

  const saveMember = async (values) => {
    if (editing.id) await teamApi.update(editing.id, values)
    else await teamApi.create(values)
    setEditing(null)
    load()
  }

  const toggleActive = async (m) => {
    try {
      await teamApi.update(m.id, { is_active: !m.is_active })
      load()
    } catch (e) {
      setError(errMsg(e))
    }
  }

  const saveOrg = async (e) => {
    e.preventDefault()
    try {
      await updateOrganization({ name: orgName })
      await refreshUser()
      load()
    } catch (err) {
      setError(errMsg(err))
    }
  }

  return (
    <div className="space-y-8">
      <PageHeader title={t("nav.team")} />
      <ErrorBox>{error}</ErrorBox>

      <section className="rounded-xl bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-sm font-bold">{t("team.org")}</h2>
        <form onSubmit={saveOrg} className="flex flex-wrap items-end gap-3">
          <div className="w-72">
            <Field label={t("auth.orgName")}>
              <input className={inputCls} value={orgName} onChange={(e) => setOrgName(e.target.value)} required />
            </Field>
          </div>
          <Button type="submit">{t("common.save")}</Button>
          <div className="text-sm text-slate-500">
            {t("team.plan")}: <Badge tone="violet">{org?.plan}</Badge>
          </div>
        </form>
      </section>

      <section>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-lg font-bold">{t("team.members")}</h2>
          <Button onClick={() => setEditing({})}>+ {t("team.add")}</Button>
        </div>
        <div className="overflow-x-auto rounded-xl bg-white shadow-sm">
          <table className="w-full text-start text-sm">
            <thead className="border-b border-slate-200 text-xs text-slate-500">
              <tr>
                {["f.name", "f.email", "f.role", "f.active"].map((h) => (
                  <th key={h} className="px-4 py-3 text-start font-semibold">{t(h)}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {members.map((m) => (
                <tr key={m.id} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="cursor-pointer px-4 py-3 font-semibold" onClick={() => setEditing(m)}>
                    {m.username}
                    {(m.first_name || m.last_name) && <span className="ms-2 font-normal text-slate-500">{m.first_name} {m.last_name}</span>}
                  </td>
                  <td className="px-4 py-3">{m.email}</td>
                  <td className="px-4 py-3">{t(`role.${m.role}`)}</td>
                  <td className="px-4 py-3">
                    <input type="checkbox" className="h-4 w-4" checked={m.is_active} disabled={m.id === user.id} onChange={() => toggleActive(m)} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {editing && (
        <FormModal
          title={t(editing.id ? "common.edit" : "team.add")}
          fields={fields}
          initial={editing}
          onSave={saveMember}
          onClose={() => setEditing(null)}
        />
      )}
    </div>
  )
}
