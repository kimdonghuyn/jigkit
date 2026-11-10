import { cacheLife } from "next/cache";
import Image from "next/image";
import Link from "next/link";
import { FunnelStep } from "@/components/FunnelStep";
import { ProductCard } from "@/components/ProductCard";
import { listProducts } from "@/lib/catalog";
import { pageMetadata, site } from "@/lib/site";

export const metadata = pageMetadata({
  title: `${site.name} — hand-made mugs, notebooks and totes`,
  description: site.description,
  path: "/",
  home: true,
});

const photo = (id: string) => `https://images.unsplash.com/${id}`;

const categories = [
  { label: "Mugs", href: "/products/mug", src: photo("photo-1495100497150-fe209c585f50") },
  { label: "Paper", href: "/products/notebook", src: photo("photo-1606997875311-857add95bca0") },
  { label: "Bags", href: "/products/tote", src: photo("photo-1630381260512-e3fe55c11973") },
  { label: "Workshop", href: "#workshop", src: photo("photo-1589051088132-06f36a22012a") },
];

// journeys/purchase.md: product list is "cached" — the same for every visitor, refreshed hourly.
export default async function Home() {
  "use cache";
  cacheLife("hours");
  return (
    <main>
      <FunnelStep event="purchase.browse" />
      <section className="relative h-[640px] max-sm:h-[520px]">
        <Image
          src={photo("photo-1607556671927-78a6605e290b")}
          alt="Hands shaping a bowl on a potter's wheel"
          fill
          preload
          sizes="100vw"
          className="object-cover"
        />
        <div className="absolute inset-0 bg-gradient-to-r from-black/55 via-black/15 to-transparent" />
        <div className="absolute bottom-[16%] left-[8%] max-w-[520px] pr-6 text-white">
          <h1 className="font-serif text-[64px] leading-[1.02] font-light tracking-[-.01em] max-sm:text-[44px]">
            Made slowly, used every day
          </h1>
          <p className="mt-3.5 mb-6 text-base opacity-90">
            Wheel-thrown mugs, notebooks and bags from one small workshop.
          </p>
          <Link href="#batch" className="inline-block border border-white px-5 py-2.5 text-sm">
            Shop the batch
          </Link>
        </div>
      </section>

      <p className="mx-auto max-w-[720px] px-6 py-[72px] text-center font-serif text-[28px] leading-snug font-light max-sm:text-[22px]">
        Every mug is thrown, trimmed and glazed by hand. No two are quite the same — that is the point.
      </p>

      <nav aria-label="Categories" className="grid grid-cols-4 max-sm:grid-cols-2">
        {categories.map((c) => (
          <Link key={c.label} href={c.href} className="relative block aspect-[3/4]">
            <Image src={c.src} alt="" fill sizes="(max-width: 640px) 50vw, 25vw" className="object-cover" />
            <span className="absolute top-3 left-3.5 text-[13px] text-white [text-shadow:0_1px_8px_rgba(0,0,0,.45)]">
              {c.label}
            </span>
          </Link>
        ))}
      </nav>

      <section id="batch" className="px-8 py-[72px] max-sm:px-4">
        <h2 className="mb-6 font-serif text-[30px] leading-tight">This month&apos;s batch</h2>
        <div className="grid grid-cols-3 gap-6 max-sm:grid-cols-1">
          {listProducts().map((p) => (
            <ProductCard key={p.id} product={p} sizes="(max-width: 640px) 100vw, 33vw" />
          ))}
        </div>
      </section>

      <section id="workshop" className="relative h-[520px]">
        <Image
          src={photo("photo-1790633419069-8eb46e98e6ae")}
          alt="Mugs drying on a wooden shelf in the workshop"
          fill
          sizes="100vw"
          className="object-cover"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-black/55 to-transparent" />
        <div className="absolute bottom-[14%] left-[8%] max-w-md pr-6 text-white">
          <h2 className="font-serif text-[46px] leading-none font-light max-sm:text-[34px]">Inside the workshop</h2>
          <p className="mt-3 text-sm opacity-90">
            One wheel, one kiln and two people. When a batch sells out, the next one takes about three weeks.
          </p>
        </div>
      </section>
    </main>
  );
}
