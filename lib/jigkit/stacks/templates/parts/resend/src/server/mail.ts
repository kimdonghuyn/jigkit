import "server-only";

// Sending email through Resend's HTTP API. No SDK: one request, one key, nothing to keep up to date.
// Without a key (development, or before launch) nothing is sent and the message is logged instead, so
// the rest of the app keeps working.
export type Mail = { to: string; subject: string; text: string; html?: string };

export function mailConfigured() {
  return Boolean(process.env.RESEND_API_KEY && process.env.MAIL_FROM);
}

export async function sendMail(mail: Mail, fetchImpl: typeof fetch = fetch): Promise<{ ok: boolean; id?: string; reason?: string }> {
  if (!mailConfigured()) {
    console.info(`[mail not configured] to=${mail.to} subject=${JSON.stringify(mail.subject)}`);
    return { ok: false, reason: "setup" };
  }
  const res = await fetchImpl("https://api.resend.com/emails", {
    method: "POST",
    headers: { Authorization: `Bearer ${process.env.RESEND_API_KEY}`, "Content-Type": "application/json" },
    body: JSON.stringify({ from: process.env.MAIL_FROM, to: [mail.to], subject: mail.subject, text: mail.text, html: mail.html }),
  });
  if (!res.ok) return { ok: false, reason: `resend ${res.status}` };
  const data = (await res.json()) as { id?: string };
  return { ok: true, id: data.id };
}
