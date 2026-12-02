import ResourcePage from "../components/ResourcePage"

const columns = [
  { key: "name", label: "f.name" },
  { key: "industry", label: "f.industry" },
  { key: "phone", label: "f.phone" },
  { key: "website", label: "f.website" },
]
const fields = [
  { name: "name", label: "f.name", required: true },
  { name: "industry", label: "f.industry" },
  { name: "phone", label: "f.phone", type: "tel" },
  { name: "website", label: "f.website", type: "url" },
  { name: "address", label: "f.address", type: "textarea" },
]

export default function Companies() {
  return <ResourcePage resource="companies" title="nav.companies" columns={columns} fields={fields} />
}
