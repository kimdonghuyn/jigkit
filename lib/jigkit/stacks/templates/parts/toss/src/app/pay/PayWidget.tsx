"use client";

import { useEffect, useRef, useState } from "react";
import { loadTossPayments, type TossPaymentsWidgets } from "@tosspayments/tosspayments-sdk";

// Toss's payment widget: card, bank transfer and easy pay in one box, rendered by Toss. The browser
// never sees the secret key; after the person pays, Toss sends them to /pay/success where the server
// confirms the payment with the secret key.
export function PayWidget({ clientKey, amount, orderId, orderName }: { clientKey: string; amount: number; orderId: string; orderName: string }) {
  const widgets = useRef<TossPaymentsWidgets | null>(null);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const toss = await loadTossPayments(clientKey);
        const w = toss.widgets({ customerKey: "ANONYMOUS" });
        await w.setAmount({ currency: "KRW", value: amount });
        await Promise.all([w.renderPaymentMethods({ selector: "#payment-method" }), w.renderAgreement({ selector: "#agreement" })]);
        if (!cancelled) {
          widgets.current = w;
          setReady(true);
        }
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : String(e));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [clientKey, amount]);

  async function pay() {
    try {
      await widgets.current?.requestPayment({
        orderId,
        orderName,
        successUrl: `${window.location.origin}/pay/success`,
        failUrl: `${window.location.origin}/pay/fail`,
      });
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }

  return (
    <div className="mt-6">
      <div id="payment-method" />
      <div id="agreement" />
      <button type="button" onClick={pay} disabled={!ready} className="mt-4 min-h-11 w-full rounded bg-zinc-900 px-4 font-medium text-white disabled:opacity-50">
        {amount.toLocaleString("ko-KR")}원 결제하기
      </button>
      {error ? (
        <p role="alert" className="mt-4 text-sm text-red-700">
          {error}
        </p>
      ) : null}
    </div>
  );
}
