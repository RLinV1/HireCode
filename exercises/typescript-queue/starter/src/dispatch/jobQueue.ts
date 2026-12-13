export interface Job {
  id: string;
  priority: number;
}

export class JobQueue {
  private readonly pending: Job[] = [];

  enqueue(job: Job): void {
    this.pending.push(job);
  }

  takeNext(): Job | undefined {
    if (this.pending.length === 0) return undefined;

    let next = 0;
    for (let index = 1; index < this.pending.length; index++) {
      if (this.pending[index].priority >= this.pending[next].priority) {
        next = index;
      }
    }

    return this.pending.splice(next, 1)[0];
  }
}
