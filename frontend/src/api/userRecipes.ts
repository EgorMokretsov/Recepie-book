import { apiRequest } from './client';
import type { RecipeDto } from './recipes';

/** `UserRecipeIngredient` of openapi.yaml: name plus grams. */
export interface UserRecipeIngredientInput {
  name: string;
  grams: number;
}

/** `UserRecipeInput` of openapi.yaml. */
export interface UserRecipeInput {
  name: string;
  ingredients: UserRecipeIngredientInput[];
  instructions?: string | null;
  difficulty_level?: string | null;
  cooking_time_minutes?: number | null;
  servings?: number | null;
}

/** `GET /profile/recipes`: own recipes of the token owner, newest first. */
export function listUserRecipes(token: string, signal?: AbortSignal): Promise<RecipeDto[]> {
  return apiRequest<RecipeDto[]>('/profile/recipes?limit=200', { token, signal });
}

/** `POST /profile/recipes`: create a recipe owned by the token owner. */
export function createUserRecipe(token: string, input: UserRecipeInput): Promise<RecipeDto> {
  return apiRequest<RecipeDto>('/profile/recipes', { method: 'POST', body: input, token });
}

/** `PUT /profile/recipes/{id}`: replace an owned recipe. */
export function updateUserRecipe(
  token: string,
  recipeId: number,
  input: UserRecipeInput,
): Promise<RecipeDto> {
  return apiRequest<RecipeDto>(`/profile/recipes/${recipeId}`, {
    method: 'PUT',
    body: input,
    token,
  });
}

interface MessageResponse {
  message: string;
}

/** `DELETE /profile/recipes/{id}`: delete an owned recipe. */
export function deleteUserRecipe(token: string, recipeId: number): Promise<MessageResponse> {
  return apiRequest<MessageResponse>(`/profile/recipes/${recipeId}`, {
    method: 'DELETE',
    token,
  });
}
