import { FunnelStep } from "@/components/FunnelStep";
import { pageMetadata, site } from "@/lib/site";

export const metadata = pageMetadata({ title: site.name, description: site.description, path: "/", home: true });

export default function Home() {
  return (
    <main className="mx-auto w-full max-w-3xl px-6 py-16">
      <FunnelStep event="first-visit.home" />
      <h1 className="text-3xl font-semibold tracking-tight">{site.name}</h1>
      <p className="mt-4 text-zinc-600">{site.description}</p>
    </main>
  );
}
