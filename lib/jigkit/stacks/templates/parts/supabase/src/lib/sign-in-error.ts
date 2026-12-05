// Why sign-in stopped, as a short word that /login turns into a sentence. Three different things used
// to share one sentence ("could not be sent"): asking again too soon, an expired link, and a link that
// could not be exchanged. A person can only act on the one that actually happened.

export type SignInError = "email" | "setup" | "send" | "wait" | "expired" | "link";

export const MESSAGES: Record<SignInError, string> = {
  email: "That does not look like an email address.",
  setup: "Sign-in is not set up yet: the Supabase keys are missing from .env.local.",
  send: "The link could not be sent. Try again in a minute.",
  wait: "A link is already on its way. Check your inbox, or wait a minute before asking for another.",
  expired: "That link has expired or was already used. Ask for a new one below.",
  link: "That link could not be used. Open the newest link we sent, in the same browser you asked from.",
};

// Supabase refuses a second mail to the same address within about a minute (429, over_email_send_rate_limit).
export function sendError(error: { status?: number; code?: string }): SignInError {
  return error.status === 429 || (error.code ?? "").includes("rate_limit") ? "wait" : "send";
}

// What Supabase puts on the address when the link itself is refused, before any code is issued.
export function callbackError(params: URLSearchParams): SignInError {
  return params.get("error_code") === "otp_expired" ? "expired" : "link";
}
