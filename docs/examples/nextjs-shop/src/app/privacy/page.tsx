import { pageMetadata, site } from "@/lib/site";

export const metadata = pageMetadata({
  title: "Privacy policy",
  description: `What personal data ${site.name} collects when you order, why, how long it is kept and how to ask for it to be deleted.`,
  path: "/privacy",
});

// Sample text for the demo shop. A real shop writes its own, with its legal name and contact.
export default function PrivacyPage() {
  return (
    <main className="mx-auto w-full max-w-3xl px-6 py-16 leading-7">
      <h1 className="text-3xl font-semibold tracking-tight">Privacy policy</h1>
      <p className="mt-6">This demo shop keeps no account and no payment data. An order stores the product, the quantity and the order number in memory until the server restarts.</p>
      <h2 className="mt-8 text-xl font-semibold">What we collect</h2>
      <p className="mt-2">Nothing beyond the order itself. The funnel events used to see where visitors leave stay in your browser session.</p>
      <h2 className="mt-8 text-xl font-semibold">Your rights</h2>
      <p className="mt-2">You can ask what we hold about you and have it deleted. Because nothing is kept after a restart, there is usually nothing to delete.</p>
    </main>
  );
}
