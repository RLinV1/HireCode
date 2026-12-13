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
  return readings.map(({ customerId, units }) => ({ customerId, totalUnits: units }));
}
