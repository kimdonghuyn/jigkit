// "later" work from journeys/*.md: runs after the response (next/server `after`), never inside it.
// In-memory for the starter; swap for a durable queue when jobs must survive a restart.
export type Job = { kind: "confirmation-email"; orderId: string };

export const pending: Job[] = [];
export const sent: Job[] = [];

export function enqueue(job: Job): void {
  pending.push(job);
}

export async function sendPending(): Promise<void> {
  while (pending.length) {
    const job = pending.shift()!;
    // Replace with your mail provider. Throwing here never breaks the payment page.
    sent.push(job);
  }
}
