import { cacheLife } from "next/cache";
import Link from "next/link";
import { FunnelStep } from "@/components/FunnelStep";
import { listProducts } from "@/lib/catalog";
import { formatPrice } from "@/lib/format";
import { pageMetadata, site } from "@/lib/site";

export const metadata = pageMetadata({
  title: `${site.name} — hand-made mugs, notebooks and totes`,
  description: site.description,
  path: "/",
  home: true,
});

// journeys/purchase.md: product list is "cached" — the same for every visitor, refreshed hourly.
export default async function Home() {
  "use cache";
  cacheLife("hours");
  return (
    <main className="mx-auto w-full max-w-3xl px-6 py-16">
      <FunnelStep event="purchase.browse" />
      <h1 className="text-3xl font-semibold tracking-tight">Shop</h1>
      <ul className="mt-8 divide-y">
        {listProducts().map((p) => (
          <li key={p.id} className="flex items-center justify-between py-4">
            <Link href={`/products/${p.id}`} className="font-medium underline-offset-4 hover:underline">
              {p.name}
            </Link>
            <span>{formatPrice(p.priceCents)}</span>
          </li>
        ))}
      </ul>
    </main>
  );
}
