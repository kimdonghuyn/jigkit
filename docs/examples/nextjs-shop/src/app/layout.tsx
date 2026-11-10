import type { Metadata } from "next";
import { Instrument_Sans, Newsreader } from "next/font/google";
import Link from "next/link";
import { site } from "@/lib/site";
import "./globals.css";

const sans = Instrument_Sans({ variable: "--font-instrument-sans", subsets: ["latin"] });
const serif = Newsreader({ variable: "--font-newsreader", subsets: ["latin"], weight: ["300", "400", "500"] });

export const metadata: Metadata = {
  metadataBase: new URL(site.url),
  title: { default: site.name, template: `%s · ${site.name}` },
  description: site.description,
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${sans.variable} ${serif.variable} h-full antialiased`}>
      <body className="flex min-h-full flex-col">
        <div className="flex justify-between gap-4 border-b border-line bg-cream px-8 py-2 text-xs text-muted max-sm:justify-center">
          <span>Ships in two working days</span>
          <span className="max-sm:hidden">Made by hand in small batches</span>
          <span className="max-sm:hidden">14-day returns</span>
        </div>
        <header className="grid grid-cols-[1fr_auto_1fr] items-center border-b border-line px-8 py-5 max-sm:px-4">
          <nav className="flex gap-6 text-sm max-sm:hidden">
            <Link href="/#batch">Shop</Link>
            <Link href="/products/mug">Mugs</Link>
            <Link href="/products/notebook">Paper</Link>
            <Link href="/products/tote">Bags</Link>
          </nav>
          <Link href="/" className="col-start-2 font-serif text-[22px] font-medium tracking-[.01em]">
            {site.name}
          </Link>
          <nav className="flex justify-end gap-5 text-sm">
            <Link href="/#workshop" className="max-sm:hidden">
              Our workshop
            </Link>
          </nav>
        </header>
        <nav aria-label="Shop" className="hidden justify-center gap-6 border-b border-line py-2.5 text-sm max-sm:flex">
          <Link href="/#batch">Shop</Link>
          <Link href="/products/mug">Mugs</Link>
          <Link href="/products/notebook">Paper</Link>
          <Link href="/products/tote">Bags</Link>
        </nav>
        <div className="flex-1">{children}</div>
        <footer className="grid grid-cols-[2fr_1fr_1fr] gap-8 border-t border-line px-8 pt-14 pb-10 text-sm max-sm:grid-cols-1 max-sm:px-4">
          <div>
            <div className="font-serif text-[22px] font-medium">{site.name}</div>
            <p className="mt-2 max-w-sm text-xs text-muted">
              Fictional demo shop for jigkit. Names, products and policies are made up.
            </p>
          </div>
          <div>
            <h2 className="mb-3 text-xs font-medium tracking-[.08em] text-muted uppercase">Shop</h2>
            <p className="my-1"><Link href="/products/mug">Mugs</Link></p>
            <p className="my-1"><Link href="/products/notebook">Paper</Link></p>
            <p className="my-1"><Link href="/products/tote">Bags</Link></p>
          </div>
          <div>
            <h2 className="mb-3 text-xs font-medium tracking-[.08em] text-muted uppercase">Legal</h2>
            <p className="my-1"><Link href="/privacy">Privacy policy</Link></p>
            <p className="my-1"><Link href="/terms">Terms of use</Link></p>
          </div>
        </footer>
      </body>
    </html>
  );
}
