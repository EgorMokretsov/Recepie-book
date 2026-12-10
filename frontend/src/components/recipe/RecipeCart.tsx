import { ShoppingCart } from 'lucide-react';
import { useState } from 'react';

import { ApiError } from '../../api/client';
import { buildCart } from '../../api/cart';
import type { CartLinkResponse } from '../../api/cart';
import Button from '../ui/Button';
import styles from './RecipeCart.module.css';

interface RecipeCartProps {
  token: string;
  recipeId: number;
  servings: number;
  onUnauthorized: () => void;
}

const CART_DISABLED = 'Интеграция с ВкусВилл выключена на этом стенде.';
const CART_UNAVAILABLE = 'ВкусВилл сейчас не отвечает. Попробуйте позже.';

/**
 * "Купить недостающее" on the recipe page: the same `POST /cart_link` as on the
 * recommendations screen, but for the recipe the user is already reading.
 *
 * The section is intentionally quiet: the cart is an optional external action, so a 502 or
 * a disabled integration is shown inline and never blocks the recipe itself.
 */
export default function RecipeCart({ token, recipeId, servings, onUnauthorized }: RecipeCartProps) {
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<CartLinkResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleBuild = async () => {
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      setResult(await buildCart(token, { recipe_id: recipeId, servings }));
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) {
        onUnauthorized();
        return;
      }
      if (cause instanceof ApiError && cause.status === 503) {
        setError(CART_DISABLED);
      } else if (cause instanceof ApiError && cause.status === 502) {
        setError(CART_UNAVAILABLE);
      } else {
        setError(cause instanceof Error ? cause.message : CART_UNAVAILABLE);
      }
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className={styles.section} aria-labelledby="recipe-cart-heading">
      <h2 id="recipe-cart-heading" className={styles.title}>
        Купить недостающее
      </h2>
      <p className={styles.lead}>
        Соберём корзину ВкусВилла из ингредиентов, которых нет в холодильнике.
      </p>
      <Button
        variant="outline"
        icon={<ShoppingCart size={18} />}
        disabled={busy}
        onClick={() => void handleBuild()}
      >
        {busy ? 'Собираем корзину…' : 'Собрать корзину ВкусВилл'}
      </Button>

      {error ? (
        <p className={styles.error} role="alert">
          {error}
        </p>
      ) : null}

      {result ? (
        <div className={styles.result}>
          <p className={styles.message}>{result.message}</p>
          {result.matched.length > 0 ? (
            <ul className={styles.list}>
              {result.matched.map((item) => (
                <li key={item.ingredient}>
                  {item.product_name}
                  {item.quantity > 1 ? ` × ${item.quantity}` : ''}
                </li>
              ))}
            </ul>
          ) : null}
          {result.unmatched.length > 0 ? (
            <p className={styles.unmatched}>Не нашлось: {result.unmatched.join(', ')}</p>
          ) : null}
          {result.link ? (
            <a className={styles.link} href={result.link} target="_blank" rel="noreferrer noopener">
              Открыть корзину ВкусВилл
            </a>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
