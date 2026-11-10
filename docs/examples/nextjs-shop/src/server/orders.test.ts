import { describe, expect, it } from "vitest";
import { findProduct } from "@/lib/catalog";
import { findOrder, placeOrder } from "@/server/orders";
import { pending } from "@/server/queue";

describe("placeOrder", () => {
  it("charges price times quantity and takes the items out of stock", () => {
    const before = findProduct("notebook")!.stock;
    const order = placeOrder("notebook", 2);
    expect(order.totalCents).toBe(2500);
    expect(findProduct("notebook")!.stock).toBe(before - 2);
    expect(findOrder(order.id)).toEqual(order);
  });

  it("queues the confirmation email instead of sending it during the request", () => {
    const order = placeOrder("mug", 1);
    expect(pending).toContainEqual({ kind: "confirmation-email", orderId: order.id });
  });

  it("refuses more than the stock and unknown products", () => {
    expect(() => placeOrder("tote", 99)).toThrow("not enough stock");
    expect(() => placeOrder("nope", 1)).toThrow("unknown product");
    expect(() => placeOrder("mug", 0)).toThrow("positive integer");
  });
});

describe("sendPending", () => {
  it("sends every queued email once", async () => {
    const { sendPending, sent } = await import("@/server/queue");
    const order = placeOrder("notebook", 1);
    await sendPending();
    expect(pending).toEqual([]);
    expect(sent.filter((j) => j.orderId === order.id)).toHaveLength(1);
  });
});
