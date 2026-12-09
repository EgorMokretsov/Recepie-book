import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import type { RecipeDto } from '../api/recipes';
import App from '../App';
import { TOKEN_STORAGE_KEY } from '../auth/AuthContext';

function recipe(overrides: Partial<RecipeDto> = {}): RecipeDto {
  return {
    id: 10,
    name: 'Домашние сырники',
    ingredients: 'творог — 400 г, яйцо — 50 г',
    ingredient_list: [
      { name: 'творог', quantity: '400 г', quantity_value: 400, quantity_unit: 'г' },
      { name: 'яйцо', quantity: '50 г', quantity_value: 50, quantity_unit: 'г' },
    ],
    instructions: 'Смешать и пожарить.',
    difficulty_level: null,
    source_url: null,
    cooking_time_minutes: 20,
    servings: 2,
    steps: [],
    nutrition: null,
    ...overrides,
  };
}

function jsonResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => JSON.stringify(body),
  } as Response;
}

function renderPage() {
  return render(
    <MemoryRouter initialEntries={['/my-recipes']}>
      <App />
    </MemoryRouter>,
  );
}

function mockFetch({
  initial = [recipe()],
  loadStatus = 200,
  postStatus = 201,
  deleteStatus = 200,
}: {
  initial?: RecipeDto[];
  loadStatus?: number;
  postStatus?: number;
  deleteStatus?: number;
} = {}) {
  let current = [...initial];
  const calls: { url: string; method: string; body?: string }[] = [];
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    const method = init?.method ?? 'GET';
    calls.push({ url, method, body: init?.body as string | undefined });

    if (url.includes('/profile/recipes/')) {
      const id = Number(url.split('/').pop());
      if (method === 'DELETE') {
        if (deleteStatus !== 200) {
          return jsonResponse({ error: 'Cannot delete' }, deleteStatus);
        }
        current = current.filter((item) => item.id !== id);
        return jsonResponse({ message: `Recipe ${id} deleted` });
      }
      const body = JSON.parse(String(init?.body));
      const updated = { ...current.find((item) => item.id === id), ...body, id };
      current = current.map((item) => (item.id === id ? updated : item));
      return jsonResponse(updated);
    }
    if (url.includes('/profile/recipes')) {
      if (method === 'POST') {
        if (postStatus !== 201) {
          return jsonResponse({ error: 'Cannot create' }, postStatus);
        }
        const body = JSON.parse(String(init?.body));
        const created = recipe({
          id: 11,
          name: body.name,
          ingredients: body.ingredients
            .map((i: { name: string; grams: number }) => `${i.name} — ${i.grams} г`)
            .join(', '),
          ingredient_list: body.ingredients.map((i: { name: string; grams: number }) => ({
            name: i.name,
            quantity: `${i.grams} г`,
            quantity_value: i.grams,
            quantity_unit: 'г',
          })),
        });
        current = [created, ...current];
        return jsonResponse(created, 201);
      }
      if (loadStatus !== 200) {
        return jsonResponse({ error: 'Cannot load' }, loadStatus);
      }
      return jsonResponse(current);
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

describe('my recipes page', () => {
  it('lists the own recipes with links to them', async () => {
    mockFetch();
    renderPage();

    expect(
      await screen.findByRole('heading', { level: 1, name: 'Мои рецепты' }),
    ).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Домашние сырники' })).toHaveAttribute(
      'href',
      '/recipes/10',
    );
  });

  it('creates a recipe with ingredients in grams', async () => {
    const user = userEvent.setup();
    const { calls } = mockFetch({ initial: [] });
    renderPage();

    await screen.findByRole('heading', { name: 'Мои рецепты' });
    await user.type(screen.getByLabelText('Название'), 'Тосты с сыром');
    await user.type(screen.getByLabelText('Продукт 1'), 'хлеб');
    await user.type(screen.getByLabelText('Граммы 1'), '100');
    await user.click(screen.getByRole('button', { name: 'Добавить рецепт' }));

    const post = calls.find(
      (call) => call.method === 'POST' && call.url.endsWith('/profile/recipes'),
    );
    expect(post).toBeDefined();
    expect(JSON.parse(String(post?.body))).toEqual({
      name: 'Тосты с сыром',
      ingredients: [{ name: 'хлеб', grams: 100 }],
      instructions: null,
      servings: null,
      cooking_time_minutes: null,
    });
    expect(await screen.findByRole('link', { name: 'Тосты с сыром' })).toBeInTheDocument();
  });

  it('does not send a recipe without a name or ingredients', async () => {
    const user = userEvent.setup();
    const { calls } = mockFetch({ initial: [] });
    renderPage();

    await screen.findByRole('heading', { name: 'Мои рецепты' });
    await user.click(screen.getByRole('button', { name: 'Добавить рецепт' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Введите название рецепта.');
    expect(calls.some((call) => call.method === 'POST')).toBe(false);

    await user.type(screen.getByLabelText('Название'), 'Пустой рецепт');
    await user.click(screen.getByRole('button', { name: 'Добавить рецепт' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/хотя бы один ингредиент/);
    expect(calls.some((call) => call.method === 'POST')).toBe(false);
  });

  it('edits an existing recipe with a PUT', async () => {
    const user = userEvent.setup();
    const { calls } = mockFetch();
    renderPage();

    await user.click(await screen.findByRole('button', { name: 'Изменить' }));

    const name = screen.getByLabelText('Название');
    expect(name).toHaveValue('Домашние сырники');
    expect(screen.getByLabelText('Продукт 1')).toHaveValue('творог');
    expect(screen.getByLabelText('Граммы 1')).toHaveValue(400);

    await user.clear(name);
    await user.type(name, 'Сырники с изюмом');
    await user.click(screen.getByRole('button', { name: 'Сохранить' }));

    const put = calls.find((call) => call.method === 'PUT');
    expect(put).toBeDefined();
    expect(JSON.parse(String(put?.body)).name).toBe('Сырники с изюмом');
  });

  it('deletes a recipe from the list', async () => {
    const user = userEvent.setup();
    const { calls } = mockFetch();
    renderPage();

    const row = (await screen.findByRole('link', { name: 'Домашние сырники' })).closest(
      'li',
    ) as HTMLElement;
    await user.click(within(row).getByRole('button', { name: 'Удалить' }));

    expect(screen.queryByRole('link', { name: 'Домашние сырники' })).toBeNull();
    expect(
      screen.getByText('Пока нет своих рецептов — добавьте первый справа.'),
    ).toBeInTheDocument();
    expect(calls.some((call) => call.method === 'DELETE')).toBe(true);
  });

  it('saves the optional servings, time and a second ingredient', async () => {
    const user = userEvent.setup();
    const { calls } = mockFetch({ initial: [] });
    renderPage();

    await screen.findByRole('heading', { name: 'Мои рецепты' });
    await user.type(screen.getByLabelText('Название'), 'Салат');
    await user.type(screen.getByLabelText('Продукт 1'), 'огурец');
    await user.type(screen.getByLabelText('Граммы 1'), '150');
    await user.click(screen.getByRole('button', { name: 'Добавить продукт' }));
    await user.type(screen.getByLabelText('Продукт 2'), 'укроп');
    await user.type(screen.getByLabelText('Граммы 2'), '10');
    await user.type(screen.getByLabelText('Порции'), '4');
    await user.type(screen.getByLabelText('Время, мин'), '15');
    await user.click(screen.getByRole('button', { name: 'Добавить рецепт' }));

    const post = calls.find(
      (call) => call.method === 'POST' && call.url.endsWith('/profile/recipes'),
    );
    expect(JSON.parse(String(post?.body))).toEqual({
      name: 'Салат',
      ingredients: [
        { name: 'огурец', grams: 150 },
        { name: 'укроп', grams: 10 },
      ],
      instructions: null,
      servings: 4,
      cooking_time_minutes: 15,
    });
  });

  it('removes an ingredient row and keeps at least one', async () => {
    const user = userEvent.setup();
    mockFetch({ initial: [] });
    renderPage();

    await screen.findByRole('heading', { name: 'Мои рецепты' });
    expect(screen.getByRole('button', { name: 'Удалить продукт 1' })).toBeDisabled();

    await user.click(screen.getByRole('button', { name: 'Добавить продукт' }));
    await user.click(screen.getByRole('button', { name: 'Удалить продукт 2' }));

    expect(screen.queryByLabelText('Продукт 2')).toBeNull();
  });

  it('cancels editing and clears the form', async () => {
    const user = userEvent.setup();
    mockFetch();
    renderPage();

    await user.click(await screen.findByRole('button', { name: 'Изменить' }));
    await user.click(screen.getByRole('button', { name: 'Отмена' }));

    expect(screen.getByRole('heading', { name: 'Новый рецепт' })).toBeInTheDocument();
    expect(screen.getByLabelText('Название')).toHaveValue('');
  });

  it('reports a rejected save', async () => {
    const user = userEvent.setup();
    mockFetch({ initial: [], postStatus: 400 });
    renderPage();

    await screen.findByRole('heading', { name: 'Мои рецепты' });
    await user.type(screen.getByLabelText('Название'), 'Салат');
    await user.type(screen.getByLabelText('Продукт 1'), 'огурец');
    await user.type(screen.getByLabelText('Граммы 1'), '150');
    await user.click(screen.getByRole('button', { name: 'Добавить рецепт' }));

    expect(await screen.findByRole('alert')).toHaveTextContent(/Сервер отклонил рецепт/);
  });

  it('reports a failed delete', async () => {
    const user = userEvent.setup();
    mockFetch({ deleteStatus: 500 });
    renderPage();

    const row = (await screen.findByRole('link', { name: 'Домашние сырники' })).closest(
      'li',
    ) as HTMLElement;
    await user.click(within(row).getByRole('button', { name: 'Удалить' }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Не удалось удалить рецепт.');
    expect(screen.getByRole('link', { name: 'Домашние сырники' })).toBeInTheDocument();
  });

  it('returns to the login screen when the token is rejected', async () => {
    mockFetch({ loadStatus: 401 });
    renderPage();

    expect(await screen.findByRole('heading', { name: 'С возвращением!' })).toBeInTheDocument();
  });

  it('explains an empty list', async () => {
    mockFetch({ initial: [] });
    renderPage();

    expect(
      await screen.findByText('Пока нет своих рецептов — добавьте первый справа.'),
    ).toBeInTheDocument();
  });

  it('offers a retry after a failed load', async () => {
    const user = userEvent.setup();
    mockFetch({ loadStatus: 500 });
    renderPage();

    expect(await screen.findByRole('alert')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Повторить' }));
    expect(screen.getByRole('alert')).toBeInTheDocument();
  });
});
