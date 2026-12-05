import { describe, expect, it } from "vitest";
import { callbackError, MESSAGES, sendError } from "./sign-in-error";

describe("sendError", () => {
  it("says wait when Supabase refuses a second mail too soon", () => {
    expect(sendError({ status: 429, code: "over_email_send_rate_limit" })).toBe("wait");
    expect(sendError({ status: 429 })).toBe("wait");
    expect(sendError({ code: "over_request_rate_limit" })).toBe("wait");
  });

  it("says send for anything else", () => {
    expect(sendError({ status: 500 })).toBe("send");
    expect(sendError({})).toBe("send");
  });
});

describe("callbackError", () => {
  it("says expired when the link is old or already used", () => {
    const params = new URLSearchParams("error=access_denied&error_code=otp_expired&error_description=Email+link+is+invalid+or+has+expired");
    expect(callbackError(params)).toBe("expired");
  });

  it("says link when there is no code and no known reason", () => {
    expect(callbackError(new URLSearchParams(""))).toBe("link");
    expect(callbackError(new URLSearchParams("error=server_error"))).toBe("link");
  });
});

describe("MESSAGES", () => {
  it("has a different sentence for every reason", () => {
    const sentences = Object.values(MESSAGES);
    expect(new Set(sentences).size).toBe(sentences.length);
  });
});
