import type { MetadataRoute } from "next";
import { site } from "@/lib/site";

// Every public page. `jk launch` checks each page listed here for search and share previews.
// Add a line when you add a public page; leave out pages that belong to one visitor (checkout, account).
export default function sitemap(): MetadataRoute.Sitemap {
  return [
    { url: site.url, changeFrequency: "weekly", priority: 1 },
    { url: `${site.url}/privacy`, changeFrequency: "yearly" },
    { url: `${site.url}/terms`, changeFrequency: "yearly" },
  ];
}
