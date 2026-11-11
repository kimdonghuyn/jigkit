import { Suspense } from "react";
import { FunnelStep } from "@/components/FunnelStep";
import { privateMetadata } from "@/lib/site";
import { PayWidget } from "./PayWidget";

export const metadata = privateMetadata("Pay");

type Props = { searchParams: Promise<{ amount?: string; name?: string; order?: string }> };

// The amount and the order id come with the link (e.g. /pay?amount=12000&name=Bread&order=o-123), made by
// your order code. The server re-checks the amount when the payment is confirmed; a changed link cannot
// change what is charged for a real order.
export default function Pay({ searchParams }: Props) {
  return (
    <main className="mx-auto w-full max-w-md px-6 py-16">
      <Suspense fallback={<p className="text-zinc-600">Loading…</p>}>
        <PayBody searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

async function PayBody({ searchParams }: Props) {
  const { amount, name, order } = await searchParams;
  const value = Number(amount ?? 0);
  const orderId = order ?? "";
  const configured = Boolean(process.env.NEXT_PUBLIC_TOSS_CLIENT_KEY);
  return (
    <>
      <FunnelStep event="pay.pay" />
      <h1 className="text-2xl font-semibold tracking-tight">Pay</h1>
      <p className="mt-2 text-zinc-600">
        {name ?? "Your order"} · {value.toLocaleString("ko-KR")}원
      </p>
      {configured && Number.isInteger(value) && value > 0 && orderId ? (
        <PayWidget clientKey={process.env.NEXT_PUBLIC_TOSS_CLIENT_KEY!} amount={value} orderId={orderId} orderName={name ?? "Order"} />
      ) : (
        <p role="alert" className="mt-6 text-sm text-red-700">
          {configured ? "This link has no valid amount or order." : "Payments are not set up yet: the Toss keys are missing from .env.local."}
        </p>
      )}
    </>
  );
}
