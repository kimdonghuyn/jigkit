import { notFound } from "next/navigation";
import { connection } from "next/server";
import { Suspense } from "react";
import { FunnelStep } from "@/components/FunnelStep";
import { findProduct } from "@/lib/catalog";
import { formatPrice } from "@/lib/format";
import { privateMetadata } from "@/lib/site";
import { pay } from "./actions";

export const metadata = privateMetadata("Checkout");

type Props = { searchParams: Promise<{ product?: string }> };

export default function CheckoutPage({ searchParams }: Props) {
  return (
    <main className="mx-auto w-full max-w-3xl px-6 py-16">
      <FunnelStep event="purchase.checkout" />
      <h1 className="text-3xl font-semibold tracking-tight">Checkout</h1>
      <Suspense fallback={<p className="mt-6 text-zinc-600">Loading…</p>}>
        <CartSummary searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

async function CartSummary({ searchParams }: Props) {
  const { product: id } = await searchParams;
  await connection();
  const product = findProduct(id ?? "");
  if (!product) notFound();
  return (
    <>
      <p className="mt-6">
        1 × {product.name} — <strong>{formatPrice(product.priceCents)}</strong>
      </p>
      <form action={pay} className="mt-8">
        <input type="hidden" name="product" value={product.id} />
        <button type="submit" className="rounded bg-black px-5 py-3 text-white">
          Pay {formatPrice(product.priceCents)}
        </button>
      </form>
    </>
  );
}
