import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ArchLens Studio — Codebase Architecture & Agentic Flow Simulator",
  description:
    "Interactive local codebase architecture visualizer and step-by-step agentic system simulator.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="antialiased bg-[#0d1117] text-[#e6edf3]">{children}</body>
    </html>
  );
}
