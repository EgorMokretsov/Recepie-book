import { ThumbsDown, ThumbsUp } from 'lucide-react';

import type { RatingValue } from '../../api/ratings';
import styles from './RatingButtons.module.css';

interface RatingButtonsProps {
  value: RatingValue | null;
  busy: boolean;
  error: string | null;
  onChange: (value: RatingValue) => void;
}

/**
 * Two explicit decisions about a recipe: "Нравится" and "Не подходит".
 *
 * The choice is written as text and mirrored in `aria-pressed`, so it is readable
 * without colour.  Clicking the active button again removes the rating — the page owns
 * that toggle rule, the component only renders the state.
 */
export default function RatingButtons({ value, busy, error, onChange }: RatingButtonsProps) {
  return (
    <section className={styles.panel} aria-labelledby="rating-heading">
      <h2 id="rating-heading" className={styles.title}>
        Оцените рецепт
      </h2>
      <p className={styles.hint}>
        Оценки улучшают рекомендации: похожие рецепты поднимаются выше, неподходящие больше не
        предлагаются.
      </p>
      <div className={styles.buttons} role="group" aria-label="Оценка рецепта">
        <button
          type="button"
          className={styles.button}
          data-variant="like"
          aria-pressed={value === 'like'}
          disabled={busy}
          onClick={() => onChange('like')}
        >
          <ThumbsUp size={18} aria-hidden="true" />
          <span>Нравится</span>
        </button>
        <button
          type="button"
          className={styles.button}
          data-variant="dislike"
          aria-pressed={value === 'dislike'}
          disabled={busy}
          onClick={() => onChange('dislike')}
        >
          <ThumbsDown size={18} aria-hidden="true" />
          <span>Не подходит</span>
        </button>
      </div>
      {error ? (
        <p className={styles.error} role="alert">
          {error}
        </p>
      ) : null}
    </section>
  );
}
