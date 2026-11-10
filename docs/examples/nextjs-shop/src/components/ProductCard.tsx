import Image from "next/image";
import Link from "next/link";
import type { Product } from "@/lib/catalog";
import { formatPrice } from "@/lib/format";

export function ProductCard({ product, sizes }: { product: Product; sizes: string }) {
  return (
    <article>
      <Link href={`/products/${product.id}`} className="group block">
        <div className="relative aspect-[4/5] overflow-hidden bg-cream">
          <Image
            src={product.image.src}
            alt=""
            fill
            sizes={sizes}
            className="object-cover transition-transform duration-500 group-hover:scale-[1.02]"
          />
        </div>
        <h3 className="mt-3 font-serif text-[19px] leading-tight">{product.name}</h3>
      </Link>
      <p className="mt-0.5 text-sm text-muted">{formatPrice(product.priceCents)}</p>
    </article>
  );
}
