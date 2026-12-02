import { useEffect, useRef } from "react"
import { useLang } from "../i18n"

const CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID
const SRC = "https://accounts.google.com/gsi/client"

/** "Continue with Google". Renders nothing unless VITE_GOOGLE_CLIENT_ID is set. */
export default function GoogleButton({ onCredential }) {
  const { lang } = useLang()
  const box = useRef(null)
  const cb = useRef(onCredential)
  cb.current = onCredential

  useEffect(() => {
    if (!CLIENT_ID) return
    let cancelled = false
    const init = () => {
      if (cancelled || !window.google || !box.current) return
      window.google.accounts.id.initialize({
        client_id: CLIENT_ID,
        callback: (resp) => cb.current(resp.credential),
      })
      box.current.innerHTML = ""
      window.google.accounts.id.renderButton(box.current, {
        theme: "outline", size: "large", width: 320, text: "continue_with", locale: lang === "ar" ? "ar" : "en",
      })
    }
    if (window.google?.accounts?.id) init()
    else {
      let s = document.querySelector(`script[src="${SRC}"]`)
      if (!s) {
        s = document.createElement("script")
        s.src = SRC
        s.async = true
        document.head.appendChild(s)
      }
      s.addEventListener("load", init)
      return () => { cancelled = true; s.removeEventListener("load", init) }
    }
    return () => { cancelled = true }
  }, [lang])

  if (!CLIENT_ID) return null
  return <div className="my-4 flex justify-center" ref={box} />
}
