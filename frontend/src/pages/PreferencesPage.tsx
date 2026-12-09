import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';

import { ApiError } from '../api/client';
import { getPreferences } from '../api/ratings';
import type { Preferences } from '../api/ratings';
import { ROUTES, recipePath } from '../app/routes';
import { useAuth } from '../auth/AuthContext';
import styles from './PreferencesPage.module.css';

/**
 * Preference profile: the ratings that feed the recommendation ranking and the
 * allergies the allergen filter uses. Personal data, so the page lives behind
 * `RequireAuth` and the token is the only source of the owner.
 */
export default function PreferencesPage() {
  const { token, logout } = useAuth();
  const [preferences, setPreferences] = useState<Preferences | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  const load = useCallback(
    async (signal: AbortSignal) => {
      if (!token) {
        return;
      }
      setLoading(true);
      setError(null);
      try {
        const data = await getPreferences(token, signal);
        if (!signal.aborted) {
          setPreferences(data);
        }
      } catch (cause) {
        if (signal.aborted) {
          return;
        }
        if (cause instanceof ApiError && cause.status === 401) {
          logout();
          return;
        }
        setPreferences(null);
        setError(cause instanceof Error ? cause.message : 'Не удалось загрузить предпочтения');
      } finally {
        if (!signal.aborted) {
          setLoading(false);
        }
      }
    },
    [logout, token],
  );

  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => void load(controller.signal), 0);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [load, reloadKey]);

  if (!token) {
    return null;
  }

  if (loading && preferences === null) {
    return (
      <div className={styles.page}>
        <p className={styles.state} role="status">
          Загружаем предпочтения…
        </p>
      </div>
    );
  }

  if (error || preferences === null) {
    return (
      <div className={styles.page}>
        <div className={styles.error} role="alert">
          <span>{error ?? 'Предпочтения недоступны'}</span>
          <button
            type="button"
            className={styles.retry}
            onClick={() => setReloadKey((value) => value + 1)}
          >
            Повторить
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <h1 className={styles.title}>Профиль предпочтений</h1>
        <p className={styles.lead}>
          Оценки и аллергии, на которые опираются рекомендации. Управлять ими можно на странице
          рецепта.
        </p>
      </header>

      <section className={styles.summary} aria-label="Сводка оценок">
        <div className={styles.metric}>
          <span className={styles.metricValue}>{preferences.liked}</span>
          <span className={styles.metricLabel}>Нравится</span>
        </div>
        <div className={styles.metric}>
          <span className={styles.metricValue}>{preferences.disliked}</span>
          <span className={styles.metricLabel}>Не подходит</span>
        </div>
        <div className={styles.metric}>
          <span className={styles.metricValue}>{preferences.allergies.length}</span>
          <span className={styles.metricLabel}>Аллергии</span>
        </div>
      </section>

      <section className={styles.block} aria-labelledby="ratings-heading">
        <h2 id="ratings-heading" className={styles.blockTitle}>
          Оценённые рецепты
        </h2>
        {preferences.ratings.length === 0 ? (
          <p className={styles.empty}>
            Пока нет оценок. Откройте рецепт и отметьте его на странице рецепта.
          </p>
        ) : (
          <ul className={styles.list}>
            {preferences.ratings.map((rating) => (
              <li key={rating.recipe_id} className={styles.item}>
                <Link to={recipePath(rating.recipe_id)} className={styles.itemLink}>
                  {rating.recipe_name}
                </Link>
                <span className={styles.badge} data-value={rating.value}>
                  {rating.value === 'like' ? 'Нравится' : 'Не подходит'}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className={styles.block} aria-labelledby="allergies-heading">
        <h2 id="allergies-heading" className={styles.blockTitle}>
          Аллергии
        </h2>
        {preferences.allergies.length === 0 ? (
          <p className={styles.empty}>
            Аллергии не указаны. Рекомендации не фильтруются по составу.
          </p>
        ) : (
          <ul className={styles.chips}>
            {preferences.allergies.map((allergy) => (
              <li key={allergy} className={styles.chip}>
                {allergy}
              </li>
            ))}
          </ul>
        )}
      </section>

      <p className={styles.footer}>
        <Link to={ROUTES.fridge} className={styles.footerLink}>
          Вернуться к холодильнику
        </Link>
      </p>
    </div>
  );
}
