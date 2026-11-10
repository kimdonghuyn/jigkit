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
    <main className="mx-auto w-full max-w-3xl px-6 py-16">
      <FunnelStep event="purchase.confirmed" />
      <Suspense fallback={<p className="text-zinc-600">Loading…</p>}>
        <OrderSummary params={params} />
      </Suspense>
      <Link href="/" className="mt-8 inline-block underline">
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
      <h1 className="text-3xl font-semibold tracking-tight">Order #{order.id}</h1>
      <p className="mt-6">
        {order.quantity} × {findProduct(order.productId)?.name} — {formatPrice(order.totalCents)}
      </p>
      <p className="mt-2 text-zinc-600">A confirmation email is on its way.</p>
    </>
  );
}
