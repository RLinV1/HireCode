export interface UsageReading {
  eventId: string;
  customerId: string;
  units: number;
}

export interface CustomerUsage {
  customerId: string;
  totalUnits: number;
}

export function summarizeUsage(readings: readonly UsageReading[]): CustomerUsage[] {
  const seen = new Set<string>();
  const totals = new Map<string, number>();

  for (const { eventId, customerId, units } of readings) {
    if (seen.has(eventId)) continue;
    seen.add(eventId);
    totals.set(customerId, (totals.get(customerId) ?? 0) + units);
  }

  return Array.from(totals, ([customerId, totalUnits]) => ({ customerId, totalUnits }));
}
