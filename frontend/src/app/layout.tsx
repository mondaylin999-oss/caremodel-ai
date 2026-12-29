import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "CareModel AI",
  description: "From Healthcare Data to Trusted Models.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
