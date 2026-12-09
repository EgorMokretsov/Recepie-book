import { apiRequest } from './client';

/** `RecipeIngredient` of openapi.yaml: one row of `recipe_ingredients`. */
export interface RecipeIngredientDto {
  name: string;
  quantity: string | null;
  quantity_value?: number | null;
  quantity_unit?: string | null;
}

/** `RecipeStep` of openapi.yaml. */
export interface RecipeStepDto {
  number: number;
  text: string;
  image_url: string | null;
}

/** `RecipeNutrition` of openapi.yaml; every value is optional in the source page. */
export interface RecipeNutritionDto {
  calories_total: number | null;
  protein_total: number | null;
  fat_total: number | null;
  carbs_total: number | null;
  calories_per_100g: number | null;
  protein_per_100g: number | null;
  fat_per_100g: number | null;
  carbs_per_100g: number | null;
  source: string | null;
}

/** `Recipe` of openapi.yaml. */
export interface RecipeDto {
  id: number;
  name: string;
  ingredients: string;
  ingredient_list: RecipeIngredientDto[];
  instructions: string | null;
  difficulty_level: string | null;
  source_url: string | null;
  cooking_time_minutes: number | null;
  servings: number | null;
  steps: RecipeStepDto[];
  nutrition: RecipeNutritionDto | null;
  /** Filled only by `/recommend_recipes` and `/suggest_recipes` (openapi.yaml). */
  missing_ingredients?: string[];
}

/** `GET /recipes/{id}`: the card of one recipe. */
export function getRecipe(
  token: string,
  recipeId: string,
  signal?: AbortSignal,
): Promise<RecipeDto> {
  return apiRequest<RecipeDto>(`/recipes/${encodeURIComponent(recipeId)}`, { token, signal });
}

/** `GET /recipes?search=`: substring of the name or the ingredients (openapi.yaml). */
export function searchRecipes(
  token: string,
  params: { search: string; limit?: number; offset?: number },
  signal?: AbortSignal,
): Promise<RecipeDto[]> {
  const query = new URLSearchParams({ search: params.search });
  if (params.limit !== undefined) {
    query.set('limit', String(params.limit));
  }
  if (params.offset !== undefined) {
    query.set('offset', String(params.offset));
  }
  return apiRequest<RecipeDto[]>(`/recipes?${query.toString()}`, { token, signal });
}
