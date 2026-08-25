import "./globals.css";
import type { ReactNode } from "react";

export const metadata = {
  title: "SIH26183 — Crypto Fraud Attribution Platform",
  description: "Evidence-first crypto fraud attribution & exchange identification workbench",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen">{children}</body>
    </html>
  );
}
