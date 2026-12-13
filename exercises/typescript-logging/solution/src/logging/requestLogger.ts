export interface RequestContext {
  requestId: string;
  route: string;
  status: number;
  body: unknown;
  [key: string]: unknown;
}
export type LogSink = (line: string) => void;
export function logRequest(request: RequestContext, sink: LogSink): void {
  sink(JSON.stringify({requestId: request.requestId, route: request.route, status: request.status}));
}
