import { findProduct } from "@/lib/catalog";
import { enqueue } from "@/server/queue";

export type Order = { id: string; productId: string; quantity: number; totalCents: number };

const orders = new Map<string, Order>();
let next = 1000;

export function placeOrder(productId: string, quantity: number): Order {
  const product = findProduct(productId);
  if (!product) throw new Error(`unknown product: ${productId}`);
  if (!Number.isInteger(quantity) || quantity < 1) throw new Error("quantity must be a positive integer");
  if (quantity > product.stock) throw new Error("not enough stock");
  product.stock -= quantity;
  const order = { id: String(next++), productId, quantity, totalCents: product.priceCents * quantity };
  orders.set(order.id, order);
  enqueue({ kind: "confirmation-email", orderId: order.id }); // the page does not wait for the mail
  return order;
}

export function findOrder(id: string): Order | undefined {
  return orders.get(id);
}
