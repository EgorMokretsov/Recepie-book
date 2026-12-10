import { useCallback, useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { Link } from 'react-router-dom';

import { ApiError } from '../api/client';
import { getPreferences, updatePreferences } from '../api/ratings';
import type { Preferences } from '../api/ratings';
import { ROUTES, recipePath } from '../app/routes';
import { useAuth } from '../auth/AuthContext';
import Button from '../components/ui/Button';
import TextField from '../components/ui/TextField';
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
          Оценки, аллергии и предпочтения, на которые опираются рекомендации. Оценки ставятся на
          странице рецепта, а списки аллергий и предпочтений можно изменить здесь.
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

      <section className={styles.block} aria-labelledby="profile-settings-heading">
        <h2 id="profile-settings-heading" className={styles.blockTitle}>
          Аллергии и предпочтения
        </h2>
        <p className={styles.hint}>
          Перечислите продукты и вкусы через запятую. Пустое поле очищает список.
        </p>
        <PreferencesEditor
          token={token}
          profile={preferences}
          onSaved={setPreferences}
          onUnauthorized={logout}
        />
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

interface PreferencesEditorProps {
  token: string;
  profile: Preferences;
  onSaved: (profile: Preferences) => void;
  onUnauthorized: () => void;
}

function parseTerms(value: string): string[] {
  const terms = value
    .split(',')
    .map((term) => term.trim())
    .filter(Boolean);
  return [...new Set(terms)];
}

function PreferencesEditor({ token, profile, onSaved, onUnauthorized }: PreferencesEditorProps) {
  const [allergies, setAllergies] = useState(profile.allergies.join(', '));
  const [preferences, setPreferences] = useState((profile.preferences ?? []).join(', '));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSaving(true);
    setError(null);
    setSaved(false);
    try {
      const updated = await updatePreferences(token, {
        allergies: parseTerms(allergies),
        preferences: parseTerms(preferences),
      });
      onSaved(updated);
      setSaved(true);
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) {
        onUnauthorized();
        return;
      }
      setError(cause instanceof Error ? cause.message : 'Не удалось сохранить профиль');
    } finally {
      setSaving(false);
    }
  };

  return (
    <form className={styles.editor} onSubmit={handleSubmit}>
      <div className={styles.editorGrid}>
        <TextField
          id="profile-allergies"
          label="Аллергии"
          placeholder="молоко, орехи"
          value={allergies}
          onChange={(event) => setAllergies(event.target.value)}
        />
        <TextField
          id="profile-preferences"
          label="Предпочтения"
          placeholder="веганское, суп"
          value={preferences}
          onChange={(event) => setPreferences(event.target.value)}
        />
      </div>
      {error ? (
        <p className={styles.error} role="alert">
          {error}
        </p>
      ) : null}
      <div className={styles.editorActions}>
        <Button type="submit" disabled={saving}>
          {saving ? 'Сохраняем…' : 'Сохранить'}
        </Button>
        {saved ? (
          <span className={styles.success} role="status">
            Сохранено
          </span>
        ) : null}
      </div>
    </form>
  );
}
