import type { Metadata } from "next"
import { Barlow, Barlow_Condensed } from "next/font/google"
import AccentPicker from "../components/AccentPicker"
import "./globals.css"

const barlow = Barlow({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-body",
})

const barlowCondensed = Barlow_Condensed({
  subsets: ["latin"],
  weight: ["600", "700"],
  variable: "--font-display",
})

export const metadata: Metadata = {
  title: "CarVal: what's your car worth?",
  description:
    "Free used-car valuations from 345,804 real European listings: a price, the usual range, and what moves it.",
}

// Runs before the first paint: the saved theme, else the system setting (so a dark-mode
// visitor never sees a white flash). The accent is a palette candidate while we choose one.
const themeScript = `(function(){try{var d=document.documentElement;var t=localStorage.getItem("carval-theme");
if(t!=="light"&&t!=="dark"){t=window.matchMedia("(prefers-color-scheme: light)").matches?"light":"dark"}
d.dataset.theme=t;d.dataset.accent=localStorage.getItem("carval-accent")||"orange"}catch(e){}})()`

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode
}>) {
  return (
    // the theme attributes are set by the script above, before React hydrates
    <html lang="en" data-theme="dark" data-accent="orange" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body className={`${barlow.variable} ${barlowCondensed.variable}`}>
        {children}
        {/* TEMPORARY: compare accent colours on the real pages; remove once one is chosen */}
        <AccentPicker />
      </body>
    </html>
  )
}
