import { render, screen } from '@testing-library/react';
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
    instructions: null,
    difficulty_level: null,
    source_url: null,
    cooking_time_minutes: null,
    servings: null,
    steps: [],
    nutrition: null,
  };
}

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
  /** Answers per offset of `/recipes?search=`; the default returns two recipes. */
  pages?: Record<number, RecipeDto[]>;
  status?: number;
  /** Offsets that answer 500, used by the "next page fails" case. */
  failOffsets?: number[];
}

function mockFetch({
  pages = { 0: [recipe(1, 'Молочная каша'), recipe(2, 'Омлет')] },
  status = 200,
  failOffsets = [],
}: MockOptions = {}) {
  const calls: string[] = [];
  const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    calls.push(url);
    if (url.includes('/recipes?')) {
      const offset = Number(new URL(url).searchParams.get('offset') ?? 0);
      if (failOffsets.includes(offset)) {
        return jsonResponse({ error: 'Cannot load the page' }, 500);
      }
      return jsonResponse(pages[offset] ?? [], status);
    }
    return jsonResponse({ error: 'Not found' }, 404);
  });
  vi.stubGlobal('fetch', fetchMock);
  return { calls, fetchMock };
}

function searchInput() {
  return screen.getByRole('searchbox', { name: 'Поиск рецептов' });
}

beforeEach(() => {
  window.localStorage.setItem(TOKEN_STORAGE_KEY, 'test-token');
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('search page', () => {
  it('asks for a query before the first request', async () => {
    const { calls } = mockFetch();
    renderAt('/search');

    expect(await screen.findByRole('heading', { name: 'Поиск рецептов' })).toBeInTheDocument();
    expect(screen.getByText('Введите запрос, чтобы найти рецепты.')).toBeInTheDocument();
    expect(calls).toHaveLength(0);
  });

  it('finds the recipes of a query and links them to the recipe page', async () => {
    const user = userEvent.setup();
    const { calls } = mockFetch();
    renderAt('/search');

    await user.type(searchInput(), 'молоко{Enter}');

    expect(await screen.findByRole('link', { name: 'Молочная каша' })).toHaveAttribute(
      'href',
      '/recipes/1',
    );
    expect(screen.getByRole('link', { name: 'Омлет' })).toHaveAttribute('href', '/recipes/2');
    expect(calls.some((url) => url.includes('search=%D0%BC%D0%BE%D0%BB%D0%BE%D0%BA%D0%BE'))).toBe(
      true,
    );
  });

  it('reports an empty answer instead of an empty list', async () => {
    const user = userEvent.setup();
    mockFetch({ pages: { 0: [] } });
    renderAt('/search');

    await user.type(searchInput(), 'суп{Enter}');

    expect(await screen.findByText('По запросу «суп» ничего не найдено.')).toBeInTheDocument();
  });

  it('appends the next page with "Показать ещё"', async () => {
    const user = userEvent.setup();
    const first = Array.from({ length: 20 }, (_, index) =>
      recipe(index + 1, `Рецепт ${index + 1}`),
    );
    mockFetch({ pages: { 0: first, 20: [recipe(21, 'Последний рецепт')] } });
    renderAt('/search');

    await user.type(searchInput(), 'суп{Enter}');
    expect(await screen.findByRole('link', { name: 'Рецепт 1' })).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Показать ещё' }));
    expect(await screen.findByRole('link', { name: 'Последний рецепт' })).toBeInTheDocument();
  });

  it('offers a retry after a failed request', async () => {
    const user = userEvent.setup();
    const { calls } = mockFetch({ status: 500 });
    renderAt('/search');

    await user.type(searchInput(), 'суп{Enter}');
    expect(await screen.findByRole('alert')).toBeInTheDocument();
    const before = calls.length;
    await user.click(screen.getByRole('button', { name: 'Повторить' }));
    expect(calls.length).toBeGreaterThan(before);
  });

  it('keeps the current results when the next page fails', async () => {
    const user = userEvent.setup();
    const first = Array.from({ length: 20 }, (_, index) =>
      recipe(index + 1, `Рецепт ${index + 1}`),
    );
    mockFetch({ pages: { 0: first }, failOffsets: [20] });
    renderAt('/search');

    await user.type(searchInput(), 'суп{Enter}');
    expect(await screen.findByRole('link', { name: 'Рецепт 1' })).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Показать ещё' }));
    expect(await screen.findByRole('alert')).toBeInTheDocument();
    // The first page stays on screen: a failed second page is not a reason to drop it.
    expect(screen.getByRole('link', { name: 'Рецепт 1' })).toBeInTheDocument();
  });

  it('returns to the login screen when the token is rejected', async () => {
    const user = userEvent.setup();
    mockFetch({ status: 401 });
    renderAt('/search');

    await user.type(searchInput(), 'суп{Enter}');
    expect(await screen.findByRole('heading', { name: 'С возвращением!' })).toBeInTheDocument();
  });

  it('clears the results for a blank query', async () => {
    const user = userEvent.setup();
    mockFetch();
    renderAt('/search');

    await user.type(searchInput(), 'суп{Enter}');
    expect(await screen.findByRole('link', { name: 'Молочная каша' })).toBeInTheDocument();

    await user.clear(searchInput());
    await user.type(searchInput(), '   {Enter}');
    expect(await screen.findByText('Введите запрос, чтобы найти рецепты.')).toBeInTheDocument();
  });
});
