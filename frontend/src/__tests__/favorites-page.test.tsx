import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import type { RecipeDto } from '../api/recipes';
import App from '../App';
import { TOKEN_STORAGE_KEY } from '../auth/AuthContext';

function recipe(id: number, name: string): RecipeDto {
  return {
    id,
    name,
    ingredients: `${name.toLowerCase()} — ингредиенты`,
    ingredient_list: [],
    instructions: 'Сварить.',
    difficulty_level: 'Легко',
    source_url: null,
    cooking_time_minutes: 20,
    servings: 2,
    steps: [],
    nutrition: null,
  };
}

const RECIPE_PAGE = recipe(42, 'Овощная паста');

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
  favorites?: RecipeDto[];
  favoritesStatus?: number;
  /** Status of DELETE /favorite_recipes/{id}. */
  removeStatus?: number;
}

function mockFetch({
  favorites = [recipe(1, 'Молочная каша')],
  favoritesStatus = 200,
  removeStatus = 200,
}: MockOptions = {}) {
  let current = [...favorites];
  const calls: { url: string; method: string }[] = [];
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    const method = init?.method ?? 'GET';
    calls.push({ url, method });

    if (url.includes('/favorite_recipes/')) {
      const id = Number(url.split('/').pop());
      if (removeStatus !== 200) {
        return jsonResponse({ error: 'Cannot remove the favourite' }, removeStatus);
      }
      current = current.filter((item) => item.id !== id);
      return jsonResponse({ message: `Recipe ${id} removed from favourites` });
    }
    if (url.includes('/favorite_recipes')) {
      if (method === 'POST') {
        current = [...current, RECIPE_PAGE];
        return jsonResponse({ message: 'Recipe 42 added to favourites' }, 201);
      }
      return jsonResponse(current, favoritesStatus);
    }
    if (url.includes('/rating')) {
      return jsonResponse({ recipe_id: 42, value: null });
    }
    if (url.includes('/recipes/42')) {
      return jsonResponse(RECIPE_PAGE);
    }
    if (url.includes('/timers/active')) {
      return jsonResponse({ server_time: '2026-12-09T10:00:00+00:00', timers: [] });
    }
    if (url.includes('/profile/fridge')) {
      return jsonResponse([]);
    }
    if (url.includes('/profile/preferences')) {
      return jsonResponse({ liked: 0, disliked: 0, allergies: [], preferences: [], ratings: [] });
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

describe('favourites page', () => {
  it('lists the favourites and removes one without a reload', async () => {
    const user = userEvent.setup();
    const { calls } = mockFetch({
      favorites: [recipe(1, 'Молочная каша'), recipe(2, 'Омлет')],
    });
    renderAt('/favorites');

    expect(await screen.findByRole('link', { name: 'Молочная каша' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Омлет' })).toHaveAttribute('href', '/recipes/2');

    const row = screen.getByRole('link', { name: 'Омлет' }).closest('li') as HTMLElement;
    await user.click(within(row).getByRole('button', { name: 'Убрать' }));

    expect(screen.queryByRole('link', { name: 'Омлет' })).toBeNull();
    expect(
      calls.some((call) => call.method === 'DELETE' && call.url.endsWith('/favorite_recipes/2')),
    ).toBe(true);
  });

  it('keeps the row and reports a failed removal', async () => {
    const user = userEvent.setup();
    mockFetch({ favorites: [recipe(2, 'Омлет')], removeStatus: 500 });
    renderAt('/favorites');

    const row = (await screen.findByRole('link', { name: 'Омлет' })).closest('li') as HTMLElement;
    await user.click(within(row).getByRole('button', { name: 'Убрать' }));

    expect(await screen.findByRole('alert')).toHaveTextContent(/Не удалось убрать рецепт/);
    expect(screen.getByRole('link', { name: 'Омлет' })).toBeInTheDocument();
  });

  it('returns to the login screen when the token is rejected', async () => {
    mockFetch({ favoritesStatus: 401 });
    renderAt('/favorites');

    expect(await screen.findByRole('heading', { name: 'С возвращением!' })).toBeInTheDocument();
  });

  it('explains an empty list with a link to the search', async () => {
    mockFetch({ favorites: [] });
    renderAt('/favorites');

    expect(
      await screen.findByRole('heading', { name: 'Пока ничего не сохранено' }),
    ).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Перейти к поиску' })).toHaveAttribute(
      'href',
      '/search',
    );
  });

  it('offers a retry after a failed load', async () => {
    const user = userEvent.setup();
    const { calls } = mockFetch({ favoritesStatus: 500 });
    renderAt('/favorites');

    expect(await screen.findByRole('alert')).toBeInTheDocument();
    const before = calls.filter((call) => call.url.includes('/favorite_recipes')).length;
    await user.click(screen.getByRole('button', { name: 'Повторить' }));
    expect(calls.filter((call) => call.url.includes('/favorite_recipes')).length).toBeGreaterThan(
      before,
    );
  });
});

describe('favourite toggle on the recipe page', () => {
  it('adds the recipe and then removes it again', async () => {
    const user = userEvent.setup();
    const { calls } = mockFetch({ favorites: [] });
    renderAt('/recipes/42');

    const toggle = await screen.findByRole('button', { name: /^В избранное$/ });
    await user.click(toggle);

    expect(await screen.findByRole('button', { name: /^В избранном$/ })).toHaveAttribute(
      'aria-pressed',
      'true',
    );
    expect(
      calls.some((call) => call.method === 'POST' && call.url.endsWith('/favorite_recipes')),
    ).toBe(true);

    await user.click(screen.getByRole('button', { name: /^В избранном$/ }));
    expect(await screen.findByRole('button', { name: /^В избранное$/ })).toHaveAttribute(
      'aria-pressed',
      'false',
    );
    expect(
      calls.some((call) => call.method === 'DELETE' && call.url.endsWith('/favorite_recipes/42')),
    ).toBe(true);
  });
});
