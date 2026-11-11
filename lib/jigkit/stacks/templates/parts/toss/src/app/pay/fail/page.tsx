import Link from "next/link";
import { Suspense } from "react";
import { privateMetadata } from "@/lib/site";

export const metadata = privateMetadata("Payment not completed");

type Props = { searchParams: Promise<{ code?: string; message?: string }> };

export default function Fail({ searchParams }: Props) {
  return (
    <main className="mx-auto w-full max-w-md px-6 py-16">
      <h1 className="text-2xl font-semibold tracking-tight">The payment did not go through</h1>
      <Suspense fallback={null}>
        <Reason searchParams={searchParams} />
      </Suspense>
      <p className="mt-6">
        <Link href="/" className="inline-flex min-h-11 items-center underline">
          Back to the start
        </Link>
      </p>
    </main>
  );
}

async function Reason({ searchParams }: Props) {
  const { code, message } = await searchParams;
  return <p className="mt-4 text-zinc-600">{message ?? "Nothing was charged."}{code ? ` (${code})` : ""}</p>;
}
