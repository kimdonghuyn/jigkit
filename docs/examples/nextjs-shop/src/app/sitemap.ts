import type { MetadataRoute } from "next";
import { listProducts } from "@/lib/catalog";
import { site } from "@/lib/site";

// Every public page. `jk launch` checks each page listed here for search and share previews.
export default function sitemap(): MetadataRoute.Sitemap {
  return [
    { url: site.url, changeFrequency: "daily", priority: 1 },
    ...listProducts().map((p) => ({ url: `${site.url}/products/${p.id}`, changeFrequency: "weekly" as const })),
    { url: `${site.url}/privacy`, changeFrequency: "yearly" },
    { url: `${site.url}/terms`, changeFrequency: "yearly" },
  ];
}
