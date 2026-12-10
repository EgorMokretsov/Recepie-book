import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import type { Preferences } from '../api/ratings';
import type { RecipeDto } from '../api/recipes';
import App from '../App';
import { TOKEN_STORAGE_KEY } from '../auth/AuthContext';

const RECIPE: RecipeDto = {
  id: 42,
  name: 'Овощная паста',
  ingredients: 'Паста, томаты',
  ingredient_list: [{ name: 'Паста', quantity: '200 г' }],
  instructions: 'Сварите пасту.',
  difficulty_level: 'Легко',
  source_url: null,
  cooking_time_minutes: 20,
  servings: 2,
  steps: [{ number: 1, text: 'Сварите пасту.', image_url: null }],
  nutrition: null,
};

const PREFERENCES: Preferences = {
  liked: 1,
  disliked: 1,
  allergies: ['milk'],
  preferences: ['vegan'],
  ratings: [
    {
      recipe_id: 7,
      recipe_name: 'Сырники',
      value: 'dislike',
      created_at: '2026-12-09T10:00:00+00:00',
    },
    {
      recipe_id: 8,
      recipe_name: 'Омлет',
      value: 'like',
      created_at: '2026-12-08T10:00:00+00:00',
    },
  ],
};

function jsonResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => JSON.stringify(body),
  } as Response;
}

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}

interface MockOptions {
  /** Rating stored on the server before the page opens. */
  rating?: 'like' | 'dislike' | null;
  preferences?: Preferences;
  preferencesStatus?: number;
  /** Make PUT /rating answer 500. */
  ratingSaveError?: boolean;
}

function mockFetch({
  rating = null,
  preferences = PREFERENCES,
  preferencesStatus = 200,
  ratingSaveError = false,
}: MockOptions = {}) {
  let current: 'like' | 'dislike' | null = rating;
  const calls: { url: string; method: string }[] = [];
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    const method = init?.method ?? 'GET';
    calls.push({ url, method });

    if (url.includes('/rating')) {
      if (method === 'PUT') {
        if (ratingSaveError) {
          return jsonResponse({ error: 'Cannot save the rating' }, 500);
        }
        current = (JSON.parse(String(init?.body)) as { value: 'like' | 'dislike' }).value;
        return jsonResponse({
          message: 'saved',
          recipe_id: 42,
          value: current,
          created_at: '2026-12-09T10:00:00+00:00',
        });
      }
      if (method === 'DELETE') {
        current = null;
        return jsonResponse({ message: 'removed' });
      }
      return jsonResponse({ recipe_id: 42, value: current });
    }
    if (url.includes('/recipes/42')) {
      return jsonResponse(RECIPE);
    }
    if (url.includes('/timers/active')) {
      return jsonResponse({ server_time: '2026-12-09T10:00:00+00:00', timers: [] });
    }
    if (url.includes('/profile/fridge')) {
      return jsonResponse([]);
    }
    if (url.includes('/profile/preferences')) {
      if (method === 'PUT') {
        const body = JSON.parse(String(init?.body)) as {
          allergies?: string[];
          preferences?: string[];
        };
        return jsonResponse({
          ...preferences,
          allergies: body.allergies ?? [],
          preferences: body.preferences ?? [],
        });
      }
      return jsonResponse(preferences, preferencesStatus);
    }
    return jsonResponse({ error: 'Not found' }, 404);
  });
  vi.stubGlobal('fetch', fetchMock);
  return { calls, fetchMock };
}

beforeEach(() => {
  window.localStorage.setItem(TOKEN_STORAGE_KEY, 'test-token');
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('recipe rating', () => {
  it('stores a like, switches to a dislike and removes the rating on a second click', async () => {
    const user = userEvent.setup();
    const { calls } = mockFetch();
    renderAt('/recipes/42');

    await screen.findByRole('heading', { level: 1, name: 'Овощная паста' });
    const group = screen.getByRole('group', { name: 'Оценка рецепта' });
    const like = within(group).getByRole('button', { name: 'Нравится' });
    const dislike = within(group).getByRole('button', { name: 'Не подходит' });
    expect(like).toHaveAttribute('aria-pressed', 'false');

    await user.click(like);
    expect(like).toHaveAttribute('aria-pressed', 'true');
    expect(dislike).toHaveAttribute('aria-pressed', 'false');
    expect(calls.some((call) => call.method === 'PUT' && call.url.endsWith('/rating'))).toBe(true);

    await user.click(dislike);
    expect(dislike).toHaveAttribute('aria-pressed', 'true');
    expect(like).toHaveAttribute('aria-pressed', 'false');

    await user.click(dislike);
    expect(dislike).toHaveAttribute('aria-pressed', 'false');
    expect(calls.some((call) => call.method === 'DELETE' && call.url.endsWith('/rating'))).toBe(
      true,
    );
  });

  it('keeps the previous state and reports a failed save', async () => {
    const user = userEvent.setup();
    mockFetch({ ratingSaveError: true });
    renderAt('/recipes/42');

    const group = await screen.findByRole('group', { name: 'Оценка рецепта' });
    await user.click(within(group).getByRole('button', { name: 'Нравится' }));

    expect(await screen.findByRole('alert')).toHaveTextContent(/Не удалось сохранить оценку/);
    expect(within(group).getByRole('button', { name: 'Нравится' })).toHaveAttribute(
      'aria-pressed',
      'false',
    );
  });

  it('shows the stored rating of the recipe', async () => {
    mockFetch({ rating: 'like' });
    renderAt('/recipes/42');

    const group = await screen.findByRole('group', { name: 'Оценка рецепта' });
    expect(within(group).getByRole('button', { name: 'Нравится' })).toHaveAttribute(
      'aria-pressed',
      'true',
    );
  });
});

describe('preference profile', () => {
  it('lists ratings with their totals and the allergies', async () => {
    mockFetch();
    renderAt('/preferences');

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Профиль предпочтений' }),
    ).toBeInTheDocument();
    const disliked = screen.getByRole('link', { name: 'Сырники' });
    expect(disliked).toHaveAttribute('href', '/recipes/7');
    expect(screen.getByRole('link', { name: 'Омлет' })).toHaveAttribute('href', '/recipes/8');
    // The badge of the row, not the summary label with the same text.
    expect(
      within(disliked.closest('li') as HTMLElement).getByText('Не подходит'),
    ).toBeInTheDocument();
    expect(screen.getByText('milk')).toBeInTheDocument();
    expect(screen.getAllByText('Аллергии').length).toBeGreaterThan(1);
  });

  it('shows an empty state when nothing is rated and no allergy is set', async () => {
    mockFetch({
      preferences: { liked: 0, disliked: 0, allergies: [], preferences: [], ratings: [] },
    });
    renderAt('/preferences');

    expect(await screen.findByText(/Пока нет оценок/)).toBeInTheDocument();
    expect(screen.getByText(/Аллергии не указаны/)).toBeInTheDocument();
  });

  it('saves edited allergies and preferences', async () => {
    const user = userEvent.setup();
    const { calls } = mockFetch();
    renderAt('/preferences');

    await screen.findByRole('heading', { name: 'Профиль предпочтений' });
    const allergies = screen.getByRole('textbox', { name: 'Аллергии' });
    const preferences = screen.getByRole('textbox', { name: 'Предпочтения' });

    await user.clear(allergies);
    await user.type(allergies, 'nuts, soy');
    await user.clear(preferences);
    await user.type(preferences, 'vegan');
    await user.click(screen.getByRole('button', { name: 'Сохранить' }));

    expect(await screen.findByText('Сохранено')).toBeInTheDocument();
    const save = calls.find(
      (call) => call.method === 'PUT' && call.url.includes('/profile/preferences'),
    );
    expect(save).toBeDefined();
    expect(screen.getByText('nuts')).toBeInTheDocument();
  });

  it('returns to the login screen when the token is rejected', async () => {
    mockFetch({ preferencesStatus: 401 });
    renderAt('/preferences');

    expect(await screen.findByRole('heading', { name: 'С возвращением!' })).toBeInTheDocument();
  });

  it('offers a retry after a failed load', async () => {
    const user = userEvent.setup();
    const { calls } = mockFetch({ preferencesStatus: 500 });
    renderAt('/preferences');

    expect(await screen.findByRole('alert')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Повторить' }));

    expect(
      calls.filter((call) => call.url.includes('/profile/preferences')).length,
    ).toBeGreaterThan(1);
  });
});
