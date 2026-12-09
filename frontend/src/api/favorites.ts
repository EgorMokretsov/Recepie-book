import { apiRequest } from './client';
import type { RecipeDto } from './recipes';

interface MessageResponse {
  message: string;
}

/** `GET /favorite_recipes`: the favourites of the token owner, newest first. */
export function listFavorites(token: string, signal?: AbortSignal): Promise<RecipeDto[]> {
  return apiRequest<RecipeDto[]>('/favorite_recipes?limit=200', { token, signal });
}

/** `POST /favorite_recipes`: add one recipe to the favourites (idempotent). */
export function addFavorite(token: string, recipeId: number): Promise<MessageResponse> {
  return apiRequest<MessageResponse>('/favorite_recipes', {
    method: 'POST',
    body: { recipe_id: recipeId },
    token,
  });
}

/** `DELETE /favorite_recipes/{id}`: remove one recipe from the token owner's list. */
export function removeFavorite(token: string, recipeId: number): Promise<MessageResponse> {
  return apiRequest<MessageResponse>(`/favorite_recipes/${recipeId}`, {
    method: 'DELETE',
    token,
  });
}
