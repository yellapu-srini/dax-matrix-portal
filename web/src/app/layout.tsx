import type { Metadata } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import { cookies } from "next/headers";

import "./globals.css";
import { AppShell } from "@/components/AppShell";
import { QueryProvider } from "@/lib/query-provider";
import { THEME_COOKIE, type Theme } from "@/lib/theme";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

const jetbrains = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-jetbrains",
  display: "swap",
});

export const metadata: Metadata = {
  title: "MATRIX — powered by DAX Studio",
  description: "Autonomous SDLC portal",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const cookieTheme = cookies().get(THEME_COOKIE)?.value;
  const theme: Theme = cookieTheme === "dark" ? "dark" : "light";
  return (
    <html
      lang="en"
      data-theme={theme}
      className={`${inter.variable} ${jetbrains.variable}`}
    >
      <body className="bg-canvas text-ink antialiased">
        <QueryProvider>
          <AppShell initialTheme={theme}>{children}</AppShell>
        </QueryProvider>
      </body>
    </html>
  );
}
