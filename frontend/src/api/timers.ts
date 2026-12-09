import { apiRequest } from './client';

/** `Timer` of openapi.yaml: an absolute deadline owned by the server. */
export interface TimerDto {
  id: number;
  recipe_id: number;
  label: string;
  duration_seconds: number;
  started_at: string;
  ends_at: string;
  remaining_seconds: number;
  status: 'running' | 'finished' | 'cancelled';
}

/** `ActiveTimersResponse` of openapi.yaml. */
export interface ActiveTimersResponse {
  server_time: string;
  timers: TimerDto[];
}

interface TimerCreatedResponse {
  server_time: string;
  timer: TimerDto;
}

interface MessageResponse {
  message: string;
}

/** `GET /timers/active`: running timers of the token owner plus the server clock. */
export function listActiveTimers(
  token: string,
  signal?: AbortSignal,
): Promise<ActiveTimersResponse> {
  return apiRequest<ActiveTimersResponse>('/timers/active', { token, signal });
}

/** `POST /timers`: start a timer; without a duration the server uses the recipe time. */
export function startTimer(
  token: string,
  input: { recipe_id: number; duration_seconds?: number; label?: string },
): Promise<TimerCreatedResponse> {
  return apiRequest<TimerCreatedResponse>('/timers', { method: 'POST', body: input, token });
}

/** `DELETE /timers/{id}`: cancel one timer of the token owner. */
export function cancelTimer(token: string, timerId: number): Promise<MessageResponse> {
  return apiRequest<MessageResponse>(`/timers/${timerId}`, { method: 'DELETE', token });
}
