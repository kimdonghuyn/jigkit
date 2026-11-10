import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { Suspense } from "react";
import { FunnelStep } from "@/components/FunnelStep";
import { ProductCard } from "@/components/ProductCard";
import { findProduct, listProducts } from "@/lib/catalog";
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
    <main>
      <FunnelStep event="purchase.product" />
      <Suspense fallback={<p className="px-8 py-16 text-muted">Loading…</p>}>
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
  const others = listProducts().filter((p) => p.id !== product.id);
  return (
    <>
      <section className="grid grid-cols-[1.15fr_1fr] max-md:grid-cols-1">
        <div className="relative aspect-[4/5] bg-cream">
          <Image
            src={product.image.src}
            alt={product.image.alt}
            fill
            preload
            sizes="(max-width: 768px) 100vw, 55vw"
            className="object-cover"
          />
        </div>
        <div className="flex flex-col justify-center px-[10%] py-16 max-md:px-4">
          <p className="text-xs tracking-[.08em] text-muted uppercase">
            <Link href="/#batch">This month&apos;s batch</Link>
          </p>
          <h1 className="mt-3 font-serif text-[44px] leading-[1.05] font-light">{product.name}</h1>
          <p className="mt-4 max-w-md leading-relaxed text-muted">{product.blurb}</p>
          <p className="mt-6 font-serif text-2xl">{formatPrice(product.priceCents)}</p>
          <p className="mt-1 text-sm text-muted">
            {product.stock > 0 ? `${product.stock} left in this batch` : "Sold out — next batch in about three weeks"}
          </p>
          {product.stock > 0 && (
            <Link
              href={`/checkout?product=${product.id}`}
              className="mt-8 self-start bg-ink px-7 py-3.5 text-sm text-paper"
            >
              Add to cart
            </Link>
          )}
          <dl className="mt-10 grid max-w-md grid-cols-[auto_1fr] gap-x-6 gap-y-2 border-t border-line pt-6 text-sm">
            <dt className="text-muted">Shipping</dt>
            <dd>Within two working days</dd>
            <dt className="text-muted">Returns</dt>
            <dd>Unused, within 14 days</dd>
          </dl>
        </div>
      </section>
      <section className="px-8 py-[72px] max-sm:px-4">
        <h2 className="mb-6 font-serif text-[30px] leading-tight">Also in the batch</h2>
        <div className="grid grid-cols-3 gap-6 max-sm:grid-cols-1">
          {others.map((p) => (
            <ProductCard key={p.id} product={p} sizes="(max-width: 640px) 100vw, 33vw" />
          ))}
        </div>
      </section>
    </>
  );
}
