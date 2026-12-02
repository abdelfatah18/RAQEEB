import api from "./client"

/** Generic CRUD helper for a DRF router resource, e.g. crud("leads"). */
export function crud(name) {
  const base = `${name}/`
  return {
    list: (params) => api.get(base, { params }).then((r) => r.data),
    get: (id) => api.get(`${base}${id}/`).then((r) => r.data),
    create: (data) => api.post(base, data).then((r) => r.data),
    update: (id, data) => api.patch(`${base}${id}/`, data).then((r) => r.data),
    remove: (id) => api.delete(`${base}${id}/`),
  }
}

export const leadsApi = crud("leads")
export const dealsApi = crud("deals")
export const tasksApi = crud("tasks")
export const notesApi = crud("notes")
export const teamApi = crud("auth/team")

export const convertLead = (id, body = {}) => api.post(`leads/${id}/convert/`, body).then((r) => r.data)
export const getBoard = () => api.get("deals/board/").then((r) => r.data)
export const getDashboard = () => api.get("dashboard/").then((r) => r.data)
export const getOrganization = () => api.get("auth/organization/").then((r) => r.data)
export const updateOrganization = (data) => api.patch("auth/organization/", data).then((r) => r.data)

export const getSubscription = () => api.get("billing/subscription/").then((r) => r.data)
export const startCheckout = (plan, phone) => api.post("billing/checkout/", { plan, phone }).then((r) => r.data)
export const mockConfirm = (reference) => api.post("billing/mock-confirm/", { reference }).then((r) => r.data)

export const aiStatus = () => api.get("ai/status/").then((r) => r.data)
export const aiScoreLead = (lead, lang) => api.post("ai/score-lead/", { lead, lang }).then((r) => r.data)
export const aiSummarize = (kind, id, lang) => api.post("ai/summarize/", { kind, id, lang }).then((r) => r.data)
export const aiNextStep = (deal, lang) => api.post("ai/next-step/", { deal, lang }).then((r) => r.data)
export const aiDraft = (kind, id, channel, goal, lang) =>
  api.post("ai/draft/", { kind, id, channel, goal, lang }).then((r) => r.data)

export const importFile = (resource, file, dryRun) => {
  const fd = new FormData()
  fd.append("file", file)
  fd.append("dry_run", dryRun ? "true" : "false")
  return api.post(`import/${resource}/`, fd).then((r) => r.data)
}

/** Download a file from an authenticated endpoint (needs the JWT header, so no plain <a href>). */
export async function downloadFile(path, filename) {
  try {
    const r = await api.get(path, { responseType: "blob" })
    const url = URL.createObjectURL(r.data)
    const a = document.createElement("a")
    a.href = url
    a.download = filename
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
  } catch (err) {
    // error bodies arrive as Blobs when responseType is "blob"
    if (err.response?.data instanceof Blob) {
      try {
        err.response.data = JSON.parse(await err.response.data.text())
      } catch { /* keep as is */ }
    }
    throw err
  }
}

// ---- account flows (public endpoints: no token needed) ----
export const verifyEmail = (uid, token) => api.post("auth/verify-email/", { uid, token }).then((r) => r.data)
export const resendVerification = (email) => api.post("auth/resend-verification/", { email }).then((r) => r.data)
export const forgotPassword = (email) => api.post("auth/forgot-password/", { email }).then((r) => r.data)
export const resetPassword = (uid, token, password) =>
  api.post("auth/reset-password/", { uid, token, password }).then((r) => r.data)
export const updateMe = (data) => api.patch("auth/me/", data).then((r) => r.data)
