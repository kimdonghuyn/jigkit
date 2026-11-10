"use client";

import { useEffect } from "react";
import { track } from "@/lib/funnel";

export function FunnelStep({ event }: { event: string }) {
  useEffect(() => track(event), [event]);
  return null;
}
