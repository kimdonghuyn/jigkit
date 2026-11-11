import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { mailConfigured, sendMail } from "./mail";

const env = { ...process.env };

describe("sendMail", () => {
  beforeEach(() => {
    process.env.RESEND_API_KEY = "re_test_key";
    process.env.MAIL_FROM = "Shop <hello@example.com>";
  });
  afterEach(() => {
    process.env = { ...env };
  });

  it("posts one request to Resend with the key and the message", async () => {
    const fetchImpl = vi.fn(async () => new Response(JSON.stringify({ id: "msg_1" }), { status: 200 }));
    const result = await sendMail({ to: "a@example.com", subject: "Your order", text: "Thanks" }, fetchImpl as unknown as typeof fetch);
    expect(result).toEqual({ ok: true, id: "msg_1" });
    const [url, init] = fetchImpl.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("https://api.resend.com/emails");
    expect((init.headers as Record<string, string>).Authorization).toBe("Bearer re_test_key");
    expect(JSON.parse(init.body as string)).toMatchObject({ to: ["a@example.com"], subject: "Your order", from: "Shop <hello@example.com>" });
  });

  it("reports a failed send instead of throwing", async () => {
    const fetchImpl = vi.fn(async () => new Response("nope", { status: 422 }));
    expect(await sendMail({ to: "a@example.com", subject: "x", text: "y" }, fetchImpl as unknown as typeof fetch)).toEqual({ ok: false, reason: "resend 422" });
  });

  it("sends nothing while the key is missing", async () => {
    delete process.env.RESEND_API_KEY;
    expect(mailConfigured()).toBe(false);
    const fetchImpl = vi.fn();
    expect(await sendMail({ to: "a@example.com", subject: "x", text: "y" }, fetchImpl as unknown as typeof fetch)).toEqual({ ok: false, reason: "setup" });
    expect(fetchImpl).not.toHaveBeenCalled();
  });
});
