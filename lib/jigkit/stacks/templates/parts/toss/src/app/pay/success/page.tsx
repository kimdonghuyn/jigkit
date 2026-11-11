import { redirect } from "next/navigation";
import { connection } from "next/server";
import { Suspense } from "react";
import { FunnelStep } from "@/components/FunnelStep";
import { privateMetadata } from "@/lib/site";
import { confirmPayment } from "@/server/payments";

export const metadata = privateMetadata("Payment");

type Props = { searchParams: Promise<{ paymentKey?: string; orderId?: string; amount?: string }> };

// Toss sends the person here after they paid. Nothing is final until the server confirms it below.
export default function Success({ searchParams }: Props) {
  return (
    <main className="mx-auto w-full max-w-md px-6 py-16">
      <Suspense fallback={<p className="text-zinc-600">Confirming your payment…</p>}>
        <Confirm searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

async function Confirm({ searchParams }: Props) {
  await connection();
  const { paymentKey, orderId, amount } = await searchParams;
  if (!paymentKey || !orderId || !amount) redirect("/pay/fail?code=MISSING");
  // In a real order flow, read the expected amount from your own order record here and refuse a mismatch.
  const result = await confirmPayment({ paymentKey, orderId, amount: Number(amount) });
  if (!result.ok) redirect(`/pay/fail?code=${encodeURIComponent(result.code ?? result.reason)}`);
  return (
    <>
      <FunnelStep event="pay.done" />
      <h1 className="text-2xl font-semibold tracking-tight">Paid</h1>
      <p className="mt-4 text-zinc-600">
        Order {result.orderId} · {result.amount.toLocaleString("ko-KR")}원{result.method ? ` · ${result.method}` : ""}
      </p>
    </>
  );
}
