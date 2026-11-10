import { expect, it } from "vitest";
import { pageMetadata, privateMetadata } from "./site";

it("gives a public page its canonical address, share preview and card image", () => {
  const meta = pageMetadata({ title: "Pricing", description: "What it costs.", path: "/pricing" });
  expect(meta.alternates?.canonical).toBe("/pricing");
  expect(meta.openGraph).toMatchObject({ url: "/pricing", title: "Pricing", description: "What it costs." });
  expect(meta.openGraph?.images).toEqual([expect.objectContaining({ url: "/opengraph-image" })]);
  expect(meta.twitter).toMatchObject({ card: "summary_large_image" });
});

it("keeps private pages out of search results", () => {
  expect(privateMetadata("Checkout").robots).toEqual({ index: false, follow: false });
});
