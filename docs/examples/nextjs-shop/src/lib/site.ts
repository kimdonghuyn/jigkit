import type { Metadata } from "next";

// The public name and address of the site, in one place. SITE_URL is set where the site is hosted;
// on Vercel the production domain is used when SITE_URL is not set. Until either exists the address
// is localhost, and `jk launch` refuses it: shared links and search results would lead nowhere.
const vercel = process.env.VERCEL_PROJECT_PRODUCTION_URL;

export const site = {
  name: "Kiln & Paper",
  description:
    "Hand-made stoneware mugs, dot-grid notebooks and canvas totes, packed by hand and shipped in two days.",
  url: process.env.SITE_URL ?? (vercel ? `https://${vercel}` : "http://localhost:3000"),
  locale: "en_US",
};

/** Title, description, canonical address and share preview for one public page. */
export function pageMetadata(page: { title: string; description: string; path: string; home?: boolean }): Metadata {
  return {
    title: page.home ? { absolute: page.title } : page.title,
    description: page.description,
    alternates: { canonical: page.path },
    openGraph: {
      type: "website",
      siteName: site.name,
      locale: site.locale,
      url: page.path,
      title: page.title,
      description: page.description,
      // A page that sets openGraph replaces its parents' openGraph completely (Next.js merges metadata
      // shallowly), so the site-wide card from app/opengraph-image.tsx is named here explicitly.
      images: [{ url: "/opengraph-image", width: 1200, height: 630, alt: site.name }],
    },
    twitter: { card: "summary_large_image", title: page.title, description: page.description },
  };
}

/** Pages that only make sense inside a visit (checkout, an order): kept out of search results. */
export function privateMetadata(title: string): Metadata {
  return { title, robots: { index: false, follow: false } };
}
