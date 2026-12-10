import { apiRequest } from './client';

/** `RatingInput`/`RatingStatus` of openapi.yaml: one decision about one recipe. */
export type RatingValue = 'like' | 'dislike';

export interface RatingStatus {
  recipe_id: number;
  value: RatingValue | null;
}

export interface RatingResponse {
  message: string;
  recipe_id: number;
  value: RatingValue;
  created_at: string;
}

/** `RatedRecipe` of openapi.yaml: a rating with the recipe name for the profile. */
export interface RatedRecipe {
  recipe_id: number;
  recipe_name: string;
  value: RatingValue;
  created_at: string;
}

/** `Preferences` of openapi.yaml: ratings, their totals and the allergies. */
export interface Preferences {
  liked: number;
  disliked: number;
  allergies: string[];
  preferences: string[];
  ratings: RatedRecipe[];
}

export interface PreferencesInput {
  allergies: string[];
  preferences: string[];
}

interface MessageResponse {
  message: string;
}

/** `GET /recipes/{id}/rating`: the current decision (``value`` is null if not rated). */
export function getRating(
  token: string,
  recipeId: number,
  signal?: AbortSignal,
): Promise<RatingStatus> {
  return apiRequest<RatingStatus>(`/recipes/${recipeId}/rating`, { token, signal });
}

/** `PUT /recipes/{id}/rating`: store ``like`` or ``dislike`` (idempotent). */
export function rateRecipe(
  token: string,
  recipeId: number,
  value: RatingValue,
): Promise<RatingResponse> {
  return apiRequest<RatingResponse>(`/recipes/${recipeId}/rating`, {
    method: 'PUT',
    body: { value },
    token,
  });
}

/** `DELETE /recipes/{id}/rating`: remove the decision of the token owner. */
export function removeRating(token: string, recipeId: number): Promise<MessageResponse> {
  return apiRequest<MessageResponse>(`/recipes/${recipeId}/rating`, {
    method: 'DELETE',
    token,
  });
}

/** `GET /profile/preferences`: the preference profile of the token owner. */
export function getPreferences(token: string, signal?: AbortSignal): Promise<Preferences> {
  return apiRequest<Preferences>('/profile/preferences', { token, signal });
}

/** `PUT /profile/preferences`: replace allergies and preferences, return the profile. */
export function updatePreferences(token: string, input: PreferencesInput): Promise<Preferences> {
  return apiRequest<Preferences>('/profile/preferences', {
    method: 'PUT',
    body: input,
    token,
  });
}
