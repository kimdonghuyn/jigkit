import type { MetadataRoute } from "next";
import { site } from "@/lib/site";

// Pages that belong to one visitor (checkout, account, orders) go in `disallow`.
export default function robots(): MetadataRoute.Robots {
  return {
    rules: { userAgent: "*", allow: "/", disallow: [] },
    sitemap: `${site.url}/sitemap.xml`,
  };
}
