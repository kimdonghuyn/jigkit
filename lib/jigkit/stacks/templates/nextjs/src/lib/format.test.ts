import { describe, expect, it } from "vitest";
import { formatPrice } from "./format";

describe("formatPrice", () => {
  it("formats whole cents as currency", () => {
    expect(formatPrice(1999)).toBe("$19.99");
    expect(formatPrice(0)).toBe("$0.00");
  });

  it("rejects fractional cents instead of rounding silently", () => {
    expect(() => formatPrice(19.5)).toThrow(TypeError);
  });
});
