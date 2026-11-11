import "server-only";

// Toss Payments, server side. The browser collects the payment with Toss's widget (client key); the
// money only moves when this server confirms it with the secret key. Never let the client decide the
// amount: compare what Toss reports with what the order says before calling confirm.
export type Confirm = { paymentKey: string; orderId: string; amount: number };
export type Confirmed = { ok: true; paymentKey: string; orderId: string; amount: number; method?: string; approvedAt?: string };
export type Failed = { ok: false; reason: string; code?: string };

export function paymentsConfigured() {
  return Boolean(process.env.NEXT_PUBLIC_TOSS_CLIENT_KEY && process.env.TOSS_SECRET_KEY);
}

export async function confirmPayment(c: Confirm, fetchImpl: typeof fetch = fetch): Promise<Confirmed | Failed> {
  if (!paymentsConfigured()) return { ok: false, reason: "setup" };
  if (!Number.isInteger(c.amount) || c.amount <= 0) return { ok: false, reason: "amount" };
  const auth = Buffer.from(`${process.env.TOSS_SECRET_KEY}:`).toString("base64");
  const res = await fetchImpl("https://api.tosspayments.com/v1/payments/confirm", {
    method: "POST",
    headers: { Authorization: `Basic ${auth}`, "Content-Type": "application/json" },
    body: JSON.stringify({ paymentKey: c.paymentKey, orderId: c.orderId, amount: c.amount }),
  });
  const data = (await res.json().catch(() => ({}))) as Record<string, unknown>;
  if (!res.ok) return { ok: false, reason: String(data.message ?? `toss ${res.status}`), code: data.code as string | undefined };
  if (data.totalAmount !== c.amount) return { ok: false, reason: "amount mismatch" };
  return { ok: true, paymentKey: c.paymentKey, orderId: c.orderId, amount: c.amount, method: data.method as string | undefined, approvedAt: data.approvedAt as string | undefined };
}
