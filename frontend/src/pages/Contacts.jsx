import ResourcePage from "../components/ResourcePage"

const columns = [
  { key: "full_name", label: "f.name" },
  { key: "email", label: "f.email" },
  { key: "phone", label: "f.phone" },
  { key: "company", label: "f.company", lookup: "companies" },
]
const fields = [
  { name: "first_name", label: "f.firstName", required: true },
  { name: "last_name", label: "f.lastName" },
  { name: "email", label: "f.email", type: "email" },
  { name: "phone", label: "f.phone", type: "tel" },
  { name: "job_title", label: "f.jobTitle" },
  { name: "company", label: "f.company", type: "select", optionsFrom: "companies" },
]

export default function Contacts() {
  return <ResourcePage resource="contacts" title="nav.contacts" columns={columns} fields={fields} timeline="contact" />
}
