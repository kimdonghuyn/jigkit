import { pageMetadata, site } from "@/lib/site";

export const metadata = pageMetadata({
  title: "Terms of use",
  description: `The rules for ordering from ${site.name}: prices, delivery, returns within 14 days and what happens if an item is out of stock.`,
  path: "/terms",
});

// Sample text for the demo shop. A real shop writes its own.
export default function TermsPage() {
  return (
    <main className="mx-auto w-full max-w-3xl px-6 py-16 leading-7">
      <h1 className="text-3xl font-semibold tracking-tight">Terms of use</h1>
      <p className="mt-6">Prices include tax. Orders ship within two working days. You can return an unused item within 14 days for a full refund.</p>
      <p className="mt-4">If an item sells out after you order, we cancel that item and refund it the same day.</p>
    </main>
  );
}
