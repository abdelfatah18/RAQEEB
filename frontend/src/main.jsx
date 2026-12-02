import React from "react"
import ReactDOM from "react-dom/client"
import "./index.css"
import App from "./App"
import { LangProvider } from "./i18n"
import { AuthProvider } from "./context/AuthContext"

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <LangProvider>
      <AuthProvider>
        <App />
      </AuthProvider>
    </LangProvider>
  </React.StrictMode>
)
