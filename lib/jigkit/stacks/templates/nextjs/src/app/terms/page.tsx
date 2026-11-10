import { pageMetadata, site } from "@/lib/site";

export const metadata = pageMetadata({
  title: "Terms of use",
  description: `The rules for using ${site.name}: what you can expect from us, what we expect from you and how to reach us.`,
  path: "/terms",
});

// A draft. Fill every {{…}} with your real terms before launch; `jk launch` refuses the page while one is left.
export default function TermsPage() {
  return (
    <main className="mx-auto w-full max-w-3xl px-6 py-16 leading-7">
      <h1 className="text-3xl font-semibold tracking-tight">Terms of use</h1>
      <p className="mt-6">{"{{what the service is and who provides it}}"}</p>
      <h2 className="mt-8 text-xl font-semibold">Payments and refunds</h2>
      <p className="mt-2">{"{{prices, how payment works and the refund rules, or 'the service is free'}}"}</p>
      <h2 className="mt-8 text-xl font-semibold">Contact</h2>
      <p className="mt-2">{"{{contact email}}"}</p>
    </main>
  );
}
