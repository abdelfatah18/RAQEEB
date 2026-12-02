import { Link } from "react-router-dom"

export default function DashboardLayout({ children }) {
    return (
        <div className="flex min-h-screen bg-zinc-950 text-white">

            {/* Sidebar */}
            <div className="w-64 bg-zinc-900 p-5">
                <h1 className="text-2xl font-bold mb-8">
                    AI CRM
                </h1>

                <nav className="space-y-3">

                    <Link to="/" className="block hover:text-blue-400">
                        Dashboard
                    </Link>

                    <Link to="/leads" className="block hover:text-blue-400">
                        Leads
                    </Link>

                    <Link to="/customers" className="block hover:text-blue-400">
                        Customers
                    </Link>

                </nav>
            </div>

            {/* Main */}
            <div className="flex-1 p-6">

                {/* Topbar */}
                <div className="flex justify-between mb-6">
                    <h2 className="text-xl">Dashboard</h2>

                    <button className="bg-red-600 px-4 py-2 rounded">
                        Logout
                    </button>
                </div>

                {children}
            </div>

        </div>
    )
}