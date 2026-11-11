import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { confirmPayment, paymentsConfigured } from "./payments";

const env = { ...process.env };

describe("confirmPayment", () => {
  beforeEach(() => {
    process.env.NEXT_PUBLIC_TOSS_CLIENT_KEY = "test_ck_x";
    process.env.TOSS_SECRET_KEY = "test_sk_x";
  });
  afterEach(() => {
    process.env = { ...env };
  });

  it("confirms with the secret key and the exact amount", async () => {
    const fetchImpl = vi.fn(async () => new Response(JSON.stringify({ totalAmount: 12000, method: "카드", approvedAt: "2026-11-12T10:00:00+09:00" }), { status: 200 }));
    const r = await confirmPayment({ paymentKey: "pk", orderId: "order-1", amount: 12000 }, fetchImpl as unknown as typeof fetch);
    expect(r).toMatchObject({ ok: true, orderId: "order-1", amount: 12000, method: "카드" });
    const [url, init] = fetchImpl.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("https://api.tosspayments.com/v1/payments/confirm");
    expect((init.headers as Record<string, string>).Authorization).toBe(`Basic ${Buffer.from("test_sk_x:").toString("base64")}`);
  });

  it("refuses when Toss reports a different amount", async () => {
    const fetchImpl = vi.fn(async () => new Response(JSON.stringify({ totalAmount: 100 }), { status: 200 }));
    expect(await confirmPayment({ paymentKey: "pk", orderId: "o", amount: 12000 }, fetchImpl as unknown as typeof fetch)).toEqual({ ok: false, reason: "amount mismatch" });
  });

  it("passes Toss's own error message through", async () => {
    const fetchImpl = vi.fn(async () => new Response(JSON.stringify({ code: "ALREADY_PROCESSED_PAYMENT", message: "이미 처리된 결제 입니다." }), { status: 400 }));
    expect(await confirmPayment({ paymentKey: "pk", orderId: "o", amount: 12000 }, fetchImpl as unknown as typeof fetch)).toEqual({ ok: false, reason: "이미 처리된 결제 입니다.", code: "ALREADY_PROCESSED_PAYMENT" });
  });

  it("does nothing without keys or with a bad amount", async () => {
    delete process.env.TOSS_SECRET_KEY;
    expect(paymentsConfigured()).toBe(false);
    const fetchImpl = vi.fn();
    expect(await confirmPayment({ paymentKey: "pk", orderId: "o", amount: 12000 }, fetchImpl as unknown as typeof fetch)).toEqual({ ok: false, reason: "setup" });
    process.env.TOSS_SECRET_KEY = "test_sk_x";
    expect(await confirmPayment({ paymentKey: "pk", orderId: "o", amount: -5 }, fetchImpl as unknown as typeof fetch)).toEqual({ ok: false, reason: "amount" });
    expect(fetchImpl).not.toHaveBeenCalled();
  });
});
