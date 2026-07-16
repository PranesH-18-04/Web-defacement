import "./globals.css"
import type { Metadata } from "next"

export const metadata: Metadata = {
  title: "DefaceGuard | Vulnerability Assessment & Defacement Monitor",
  description: "Real-time, AI-powered website change detection and vulnerability scanning engine.",
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" className="dark">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&display=swap" rel="stylesheet" />
        <style>{`
          body {
            font-family: 'Outfit', sans-serif;
          }
        `}</style>
      </head>
      <body className="min-h-screen bg-slate-950 text-slate-100 antialiased overflow-x-hidden">
        {/* Ambient background glow elements */}
        <div className="absolute top-[-20%] left-[-10%] w-[500px] h-[500px] rounded-full bg-indigo-500/10 blur-[120px] pointer-events-none pulse-slow" />
        <div className="absolute bottom-[-10%] right-[-10%] w-[600px] h-[600px] rounded-full bg-purple-500/10 blur-[130px] pointer-events-none pulse-slow" />
        
        {children}
      </body>
    </html>
  )
}
