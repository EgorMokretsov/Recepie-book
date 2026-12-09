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

interface CartOptions {
  cartStatus?: number;
  cart?: {
    message: string;
    link: string | null;
    matched: {
      ingredient: string;
      product_id: number;
      product_name: string;
      price: number | null;
      url: string | null;
      quantity: number;
    }[];
    unmatched: string[];
  };
}

function mockFetch(recipes: RecipeDto[], status = 200, cartOptions: CartOptions = {}) {
  const calls: { url: string; method: string; body?: string }[] = [];
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    calls.push({ url, method: init?.method ?? 'GET', body: init?.body as string | undefined });
    if (url.includes('/cart_link')) {
      const cartStatus = cartOptions.cartStatus ?? 200;
      if (cartStatus !== 200) {
        return jsonResponse({ error: 'Cart failed' }, cartStatus);
      }
      return jsonResponse(
        cartOptions.cart ?? {
          message: 'Cart with 1 product(s) is ready',
          link: 'https://vkusvill.ru/mobile?basket&share=1',
          matched: [
            {
              ingredient: 'сахар',
              product_id: 1,
              product_name: 'Сахар-песок, 1 кг',
              price: 80,
              url: null,
              quantity: 2,
            },
          ],
          unmatched: ['рис'],
        },
      );
    }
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

  it('builds a Vkusvill cart with the matched products and the link', async () => {
    const user = userEvent.setup();
    const { calls } = mockFetch([PARTIAL, READY]);
    renderAt('/recommendations');

    const card = (await screen.findByRole('heading', { name: 'Молочная каша' })).closest(
      'li',
    ) as HTMLElement;
    await user.click(within(card).getByRole('button', { name: 'Собрать корзину ВкусВилл' }));

    const link = await screen.findByRole('link', { name: 'Открыть корзину ВкусВилл' });
    expect(link).toHaveAttribute('href', 'https://vkusvill.ru/mobile?basket&share=1');
    expect(screen.getByText('Сахар-песок, 1 кг × 2')).toBeInTheDocument();
    expect(screen.getByText(/Не нашлось: рис/)).toBeInTheDocument();
    const post = calls.find((call) => call.method === 'POST' && call.url.endsWith('/cart_link'));
    expect(JSON.parse(String(post?.body))).toEqual({ recipe_id: PARTIAL.id });
  });

  it('explains a disabled integration', async () => {
    const user = userEvent.setup();
    mockFetch([PARTIAL], 200, { cartStatus: 503 });
    renderAt('/recommendations');

    await user.click(await screen.findByRole('button', { name: 'Собрать корзину ВкусВилл' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/Интеграция с ВкусВилл выключена/);
  });

  it('explains an unreachable Vkusvill', async () => {
    const user = userEvent.setup();
    mockFetch([PARTIAL], 200, { cartStatus: 502 });
    renderAt('/recommendations');

    await user.click(await screen.findByRole('button', { name: 'Собрать корзину ВкусВилл' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/ВкусВилл сейчас не отвечает/);
  });

  it('shows a cart without a link when nothing was found', async () => {
    const user = userEvent.setup();
    mockFetch([PARTIAL], 200, {
      cart: {
        message: 'Vkusvill has no products for the missing ingredients',
        link: null,
        matched: [],
        unmatched: ['сахар', 'рис'],
      },
    });
    renderAt('/recommendations');

    await user.click(await screen.findByRole('button', { name: 'Собрать корзину ВкусВилл' }));

    expect(
      await screen.findByText('Vkusvill has no products for the missing ingredients'),
    ).toBeInTheDocument();
    expect(screen.getByText(/Не нашлось: сахар, рис/)).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Открыть корзину ВкусВилл' })).toBeNull();
  });

  it('returns to the login screen when the cart request is rejected', async () => {
    const user = userEvent.setup();
    mockFetch([PARTIAL], 200, { cartStatus: 401 });
    renderAt('/recommendations');

    await user.click(await screen.findByRole('button', { name: 'Собрать корзину ВкусВилл' }));
    expect(await screen.findByRole('heading', { name: 'С возвращением!' })).toBeInTheDocument();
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
    const before = calls.filter((call) => call.url.includes('/recommend_recipes')).length;
    await user.click(screen.getByRole('button', { name: 'Повторить' }));
    expect(calls.filter((call) => call.url.includes('/recommend_recipes')).length).toBeGreaterThan(
      before,
    );
  });
});
