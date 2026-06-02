import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "IND Nonclinical Summary Writer",
  description: "CTD Module 2 nonclinical summary workspace"
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}

