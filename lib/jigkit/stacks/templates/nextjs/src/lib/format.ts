/** Format an amount in minor units (cents) for display. Logic in src/lib stays free of React and Next.js. */
export function formatPrice(cents: number, currency = "USD", locale = "en-US"): string {
  if (!Number.isInteger(cents)) {
    throw new TypeError(`formatPrice expects whole cents, got ${cents}`);
  }
  return new Intl.NumberFormat(locale, { style: "currency", currency }).format(cents / 100);
}
