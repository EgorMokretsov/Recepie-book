import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import type { RecipeDto } from '../api/recipes';
import App from '../App';
import { TOKEN_STORAGE_KEY } from '../auth/AuthContext';

function recipe(overrides: Partial<RecipeDto> & Pick<RecipeDto, 'id' | 'name'>): RecipeDto {
  return {
    ingredients: '',
    ingredient_list: [],
    instructions: null,
    difficulty_level: null,
    source_url: null,
    cooking_time_minutes: null,
    servings: null,
    steps: [],
    nutrition: null,
    ...overrides,
  };
}

const PARTIAL = recipe({
  id: 1,
  name: 'Молочная каша',
  ingredients: 'молоко, сахар, рис',
  cooking_time_minutes: 25,
  difficulty_level: 'Легко',
  missing_ingredients: ['сахар', 'рис'],
});

const READY = recipe({
  id: 2,
  name: 'Омлет',
  ingredients: 'яйца, молоко',
  missing_ingredients: [],
});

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

function mockFetch(recipes: RecipeDto[], status = 200) {
  const calls: string[] = [];
  const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    calls.push(url);
    if (url.includes('/recommend_recipes')) {
      return jsonResponse({ message: 'Recommended 2 recipe(s)', recipes }, status);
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

describe('recommendations page', () => {
  it('lists the cards with what to buy and marks a fully covered recipe', async () => {
    mockFetch([PARTIAL, READY]);
    renderAt('/recommendations');

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Рекомендации' }),
    ).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Молочная каша' })).toBeInTheDocument();

    const partialCard = screen.getByRole('heading', { name: 'Молочная каша' }).closest('li');
    expect(partialCard).not.toBeNull();
    const card = within(partialCard as HTMLElement);
    expect(card.getByText('Докупить')).toBeInTheDocument();
    expect(card.getByText('сахар')).toBeInTheDocument();
    expect(card.getByText('рис')).toBeInTheDocument();
    expect(card.getByText('25 мин')).toBeInTheDocument();

    const readyCard = screen.getByRole('heading', { name: 'Омлет' }).closest('li') as HTMLElement;
    expect(within(readyCard).getByText('Все продукты есть в холодильнике')).toBeInTheDocument();
    expect(within(readyCard).queryByText('Докупить')).toBeNull();
  });

  it('links every card to the recipe page', async () => {
    mockFetch([PARTIAL]);
    renderAt('/recommendations');

    const open = await screen.findByRole('link', { name: 'Открыть рецепт' });
    expect(open).toHaveAttribute('href', '/recipes/1');
    expect(screen.getByRole('link', { name: 'Молочная каша' })).toHaveAttribute(
      'href',
      '/recipes/1',
    );
  });

  it('explains the empty answer with links to the fridge and the profile', async () => {
    mockFetch([]);
    renderAt('/recommendations');

    const heading = await screen.findByRole('heading', { name: 'Пока нечего рекомендовать' });
    const empty = heading.closest('section') as HTMLElement;
    expect(empty).not.toBeNull();
    expect(within(empty).getByRole('link', { name: 'Мой холодильник' })).toHaveAttribute(
      'href',
      '/fridge',
    );
    expect(within(empty).getByRole('link', { name: 'Профиль предпочтений' })).toHaveAttribute(
      'href',
      '/preferences',
    );
  });

  it('returns to the login screen when the token is rejected', async () => {
    mockFetch([], 401);
    renderAt('/recommendations');

    expect(await screen.findByRole('heading', { name: 'С возвращением!' })).toBeInTheDocument();
  });

  it('offers a retry after a failed load', async () => {
    const user = userEvent.setup();
    const { calls } = mockFetch([], 500);
    renderAt('/recommendations');

    expect(await screen.findByRole('alert')).toBeInTheDocument();
    const before = calls.filter((url) => url.includes('/recommend_recipes')).length;
    await user.click(screen.getByRole('button', { name: 'Повторить' }));
    expect(calls.filter((url) => url.includes('/recommend_recipes')).length).toBeGreaterThan(
      before,
    );
  });
});
