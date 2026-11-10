import { render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import Home from "./page";

vi.mock("next/cache", () => ({ cacheLife: () => {} })); // "use cache" only means something inside Next.js

it("lists every product with a link to its page", async () => {
  render(await Home());
  expect(screen.getByRole("heading", { level: 1, name: "Made slowly, used every day" })).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Stoneware mug" })).toHaveAttribute("href", "/products/mug");
});
