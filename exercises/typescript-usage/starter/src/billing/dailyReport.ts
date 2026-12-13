import { summarizeUsage, type CustomerUsage, type UsageReading } from "./summarizeUsage";

export interface DatedUsageReading extends UsageReading {
  utcDay: string;
}

export function buildDailyReport(
  utcDay: string,
  readings: readonly DatedUsageReading[],
): CustomerUsage[] {
  return summarizeUsage(readings.filter((reading) => reading.utcDay === utcDay));
}
