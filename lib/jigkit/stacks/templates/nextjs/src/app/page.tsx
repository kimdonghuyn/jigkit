import { FunnelStep } from "@/components/FunnelStep";

export default function Home() {
  return (
    <main className="mx-auto w-full max-w-3xl px-6 py-16">
      <FunnelStep event="first-visit.home" />
      <h1 className="text-3xl font-semibold tracking-tight">It works</h1>
      <p className="mt-4 text-zinc-600">
        Write the first journey in <code>journeys/</code>, then build its screens.
      </p>
    </main>
  );
}
