import { JobQueue, type Job } from "./jobQueue";

export class DispatchService {
  private readonly jobs = new JobQueue();

  submit(job: Job): void {
    this.jobs.enqueue(job);
  }

  dispatch(capacity: number): Job[] {
    const claimed: Job[] = [];
    while (claimed.length < capacity) {
      const job = this.jobs.takeNext();
      if (job === undefined) break;
      claimed.push(job);
    }
    return claimed;
  }
}
