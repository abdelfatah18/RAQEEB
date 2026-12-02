import API from "./axios"

// GET all leads
export const getLeads = async () => {
    const res = await API.get("leads/")
    return res.data
}