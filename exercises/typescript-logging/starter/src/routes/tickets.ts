import {logRequest, LogSink} from '../logging/requestLogger';
export function createTicket(request: {requestId: string; body: {text: string}}, sink: LogSink) {
  const response = {status: 201, body: {id: 1, text: request.body.text}};
  logRequest({...request, route: '/tickets', status: response.status}, sink);
  return response;
}
