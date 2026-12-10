import { apiRequest } from './client';

export interface LoginResponse {
  token: string;
}

/** `POST /login`: credentials in, JWT out (openapi.yaml, LoginResponse). */
export function loginRequest(email: string, password: string): Promise<LoginResponse> {
  return apiRequest<LoginResponse>('/login', {
    method: 'POST',
    body: { email, password },
  });
}

export interface RegisterResponse {
  message: string;
  user_id: number;
}

/** `POST /register`: create the account; the page then signs the user in. */
export function registerRequest(
  username: string,
  email: string,
  password: string,
): Promise<RegisterResponse> {
  return apiRequest<RegisterResponse>('/register', {
    method: 'POST',
    body: { username, email, password },
  });
}
