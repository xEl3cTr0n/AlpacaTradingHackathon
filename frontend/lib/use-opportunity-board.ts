"use client";
import { useEffect, useRef, useState } from "react";
import useSWR from "swr";
import { newAlerts, type OpportunityBoard, type SignalEvent } from "./opportunities";

export async function researchFetcher<T>(url: string): Promise<T> {
  const response = await fetch(url, { cache: "no-store", signal: AbortSignal.timeout(50_000) });
  if (!response.ok) throw new Error("Research data unavailable");
  return response.json() as Promise<T>;
}
export function useOpportunityBoard(dailyOnly = false) {
  const result = useSWR<OpportunityBoard>("/api/v1/scanner/opportunities" + (dailyOnly ? "?daily_only=true" : ""), researchFetcher, {
    refreshInterval: board => board?.status === "warming" ? 4_000 : !dailyOnly && board?.session_open ? 15_000 : 60_000,
    dedupingInterval: 3_000, refreshWhenHidden: false,
    refreshWhenOffline: false, errorRetryCount: 2, errorRetryInterval: 30_000,
  });
  const [alerts, setAlerts] = useState<SignalEvent[]>([]);
  const seen = useRef(new Set<string>()), baseline = useRef(true);
  const lastDelivery = useRef(0);
  useEffect(() => {
    const reset = () => { if (document.visibilityState === "hidden" || !navigator.onLine) baseline.current = true; };
    document.addEventListener("visibilitychange", reset); window.addEventListener("offline", reset);
    return () => { document.removeEventListener("visibilitychange", reset); window.removeEventListener("offline", reset); };
  }, []);
  useEffect(() => {
    if (dailyOnly) { baseline.current = true; return; }
    if (!result.data || result.error || document.visibilityState === "hidden") return;
    const now = Date.now();
    const found = newAlerts(result.data, seen.current, baseline.current || now-lastDelivery.current > 60_000, now);
    baseline.current = result.data.status === "warming"; lastDelivery.current = now;
    if (found.length) setAlerts(previous => [...found, ...previous].slice(0, 8));
  }, [dailyOnly, result.data, result.error]);
  return { ...result, alerts, dismissAlerts: () => setAlerts([]) };
}
