import { apiRequest } from './client';
import type { RecipeDto } from './recipes';

/** `Recommendation` of openapi.yaml: a message plus the recommended recipes. */
export interface RecommendationResponse {
  message: string;
  recipes: RecipeDto[];
}

/** `GET /recommend_recipes`: recipes for the fridge, allergies and ratings of the owner. */
export function getRecommendations(
  token: string,
  signal?: AbortSignal,
): Promise<RecommendationResponse> {
  return apiRequest<RecommendationResponse>('/recommend_recipes', { token, signal });
}
