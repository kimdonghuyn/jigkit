import Link from "next/link";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { Suspense } from "react";
import { FunnelStep } from "@/components/FunnelStep";
import { findProduct } from "@/lib/catalog";
import { formatPrice } from "@/lib/format";
import { privateMetadata } from "@/lib/site";
import { findOrder } from "@/server/orders";

export const metadata = privateMetadata("Your order");

type Props = { params: Promise<{ id: string }> };

export default function OrderPage({ params }: Props) {
  return (
    <main className="mx-auto w-full max-w-2xl px-8 py-24 text-center max-sm:px-4">
      <FunnelStep event="purchase.confirmed" />
      <Suspense fallback={<p className="text-muted">Loading…</p>}>
        <OrderSummary params={params} />
      </Suspense>
      <Link href="/" className="mt-10 inline-block border border-ink px-6 py-3 text-sm">
        Keep shopping
      </Link>
    </main>
  );
}

async function OrderSummary({ params }: Props) {
  const { id } = await params;
  await connection();
  const order = findOrder(id);
  if (!order) notFound();
  return (
    <>
      <p className="font-serif text-2xl font-light text-muted">Thank you</p>
      <h1 className="mt-2 font-serif text-[44px] leading-none font-light">Order #{order.id}</h1>
      <p className="mt-6">
        {order.quantity} × {findProduct(order.productId)?.name} — {formatPrice(order.totalCents)}
      </p>
      <p className="mt-2 text-sm text-muted">A confirmation email is on its way. It ships within two working days.</p>
    </>
  );
}
