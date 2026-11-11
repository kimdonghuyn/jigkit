import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import Link from "next/link";
import { site } from "@/lib/site";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  metadataBase: new URL(site.url),
  title: { default: site.name, template: `%s · ${site.name}` },
  description: site.description,
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">
        <div className="flex-1">{children}</div>
        <footer className="mx-auto flex w-full max-w-3xl items-center gap-6 px-6 py-4 text-sm text-zinc-600">
          <span>© {site.name}</span>
          <Link href="/privacy" className="inline-flex min-h-11 items-center">Privacy policy</Link>
          <Link href="/terms" className="inline-flex min-h-11 items-center">Terms of use</Link>
        </footer>
      </body>
    </html>
  );
}
