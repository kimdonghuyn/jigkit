import Image from "next/image";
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
    <main className="mx-auto w-full max-w-4xl px-8 py-16 max-sm:px-4">
      <FunnelStep event="purchase.checkout" />
      <h1 className="font-serif text-[44px] leading-none font-light">Checkout</h1>
      <Suspense fallback={<p className="mt-8 text-muted">Loading…</p>}>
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
    <div className="mt-10 grid grid-cols-[1.4fr_1fr] gap-10 max-md:grid-cols-1">
      <div className="flex gap-5 self-start border-y border-line py-6">
        <div className="relative h-32 w-26 shrink-0 bg-cream">
          <Image src={product.image.src} alt={product.image.alt} fill sizes="104px" className="object-cover" />
        </div>
        <div>
          <h2 className="font-serif text-xl">{product.name}</h2>
          <p className="mt-1 text-sm text-muted">Quantity 1</p>
          <p className="mt-3 text-sm">{formatPrice(product.priceCents)}</p>
        </div>
      </div>
      <div className="bg-cream p-7">
        <dl className="grid grid-cols-[1fr_auto] gap-y-2 text-sm">
          <dt className="text-muted">Subtotal</dt>
          <dd>{formatPrice(product.priceCents)}</dd>
          <dt className="text-muted">Shipping</dt>
          <dd>Free</dd>
          <dt className="mt-3 border-t border-line pt-3 font-medium">Total</dt>
          <dd className="mt-3 border-t border-line pt-3 font-medium">{formatPrice(product.priceCents)}</dd>
        </dl>
        <form action={pay} className="mt-6">
          <input type="hidden" name="product" value={product.id} />
          <button type="submit" className="w-full bg-ink px-6 py-3.5 text-sm text-paper">
            Pay {formatPrice(product.priceCents)}
          </button>
        </form>
        <p className="mt-3 text-xs text-muted">Demo shop: no card is charged.</p>
      </div>
    </div>
  );
}
