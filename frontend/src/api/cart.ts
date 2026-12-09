import { apiRequest } from './client';

/** `CartItem` of openapi.yaml: one product of the Vkusvill cart. */
export interface CartItem {
  ingredient: string;
  product_id: number;
  product_name: string;
  price: number | null;
  url: string | null;
  quantity: number;
}

/** `CartLinkResponse` of openapi.yaml. */
export interface CartLinkResponse {
  message: string;
  link: string | null;
  matched: CartItem[];
  unmatched: string[];
}

/** `POST /cart_link`: build a Vkusvill cart with the ingredients missing from the fridge. */
export function buildCart(
  token: string,
  input: { recipe_id: number; servings?: number },
): Promise<CartLinkResponse> {
  return apiRequest<CartLinkResponse>('/cart_link', { method: 'POST', body: input, token });
}
