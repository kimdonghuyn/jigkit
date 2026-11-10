"use server";

import { redirect } from "next/navigation";
import { after } from "next/server";
import { placeOrder } from "@/server/orders";
import { sendPending } from "@/server/queue";

export async function pay(formData: FormData) {
  const order = placeOrder(String(formData.get("product")), 1);
  after(sendPending); // journeys/purchase.md: confirmation email is "later"
  redirect(`/orders/${order.id}`);
}
