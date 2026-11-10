import Link from "next/link";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { Suspense } from "react";
import { FunnelStep } from "@/components/FunnelStep";
import { findProduct } from "@/lib/catalog";
import { formatPrice } from "@/lib/format";
import { pageMetadata } from "@/lib/site";

type Props = { params: Promise<{ id: string }> };

export async function generateMetadata({ params }: Props) {
  const product = findProduct((await params).id);
  if (!product) return { title: "Not found" };
  return pageMetadata({ title: product.name, description: product.blurb, path: `/products/${product.id}` });
}

export default function ProductPage({ params }: Props) {
  return (
    <main className="mx-auto w-full max-w-3xl px-6 py-16">
      <FunnelStep event="purchase.product" />
      <Suspense fallback={<p className="text-zinc-600">Loading…</p>}>
        <ProductDetail params={params} />
      </Suspense>
    </main>
  );
}

// journeys/purchase.md: stock count is "now" — read on every request, never prerendered.
async function ProductDetail({ params }: Props) {
  const { id } = await params;
  await connection();
  const product = findProduct(id);
  if (!product) notFound();
  return (
    <>
      <h1 className="text-3xl font-semibold tracking-tight">{product.name}</h1>
      <p className="mt-4 text-zinc-700">{product.blurb}</p>
      <p className="mt-4 text-xl">{formatPrice(product.priceCents)}</p>
      <p className="mt-2 text-zinc-600">{product.stock > 0 ? `${product.stock} in stock` : "Sold out"}</p>
      {product.stock > 0 && (
        <Link href={`/checkout?product=${product.id}`} className="mt-8 inline-block rounded bg-black px-5 py-3 text-white">
          Add to cart
        </Link>
      )}
    </>
  );
}
