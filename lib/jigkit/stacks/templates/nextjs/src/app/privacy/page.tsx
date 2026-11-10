import { pageMetadata, site } from "@/lib/site";

export const metadata = pageMetadata({
  title: "Privacy policy",
  description: `What personal data ${site.name} collects, why, how long it is kept, who else receives it and how to exercise your rights.`,
  path: "/privacy",
});

// A draft with the items Korea's Personal Information Protection Act (Art. 30) and the EU GDPR (Art. 13)
// expect a privacy policy to state. Every {{…}} must be filled with your real answers before launch —
// `jk launch` refuses the page while one is left. This is a structure, not legal advice.
export default function PrivacyPage() {
  return (
    <main className="mx-auto w-full max-w-3xl px-6 py-16 leading-7">
      <h1 className="text-3xl font-semibold tracking-tight">Privacy policy</h1>
      <p className="mt-6">{site.name} is run by {"{{legal name of the person or company}}"}.</p>
      <h2 className="mt-8 text-xl font-semibold">What we collect and why</h2>
      <p className="mt-2">{"{{each item of personal data (e.g. email address) and what it is used for}}"}</p>
      <h2 className="mt-8 text-xl font-semibold">How long we keep it</h2>
      <p className="mt-2">{"{{how long each item is kept, and how it is deleted afterwards}}"}</p>
      <h2 className="mt-8 text-xl font-semibold">Who else receives it</h2>
      <p className="mt-2">{"{{services that process data for you (hosting, email, payments) and anyone it is shared with, or 'nobody'}}"}</p>
      <h2 className="mt-8 text-xl font-semibold">Your rights</h2>
      <p className="mt-2">You can ask to see, correct or delete your personal data, or to stop its processing, by writing to {"{{contact email}}"}.</p>
      <h2 className="mt-8 text-xl font-semibold">Cookies and similar tools</h2>
      <p className="mt-2">{"{{which cookies or analytics tools are used and how to refuse them, or 'none'}}"}</p>
      <h2 className="mt-8 text-xl font-semibold">Person responsible</h2>
      <p className="mt-2">{"{{name and contact of the person responsible for personal data}}"}</p>
      <p className="mt-8 text-sm text-zinc-600">Last updated: {"{{date}}"}</p>
    </main>
  );
}
