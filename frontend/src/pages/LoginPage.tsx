import { ArrowRight, Leaf } from 'lucide-react';
import { useState } from 'react';
import type { FormEvent } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';

import { ApiError } from '../api/client';
import { ROUTES } from '../app/routes';
import loginHero from '../assets/login-hero.svg';
import { useAuth } from '../auth/AuthContext';
import Button from '../components/ui/Button';
import PasswordField from '../components/ui/PasswordField';
import TextField from '../components/ui/TextField';
import styles from './LoginPage.module.css';

interface LoginLocationState {
  from?: string;
}

type AuthMode = 'login' | 'register';

interface LoginPageProps {
  mode?: AuthMode;
}

/**
 * Login and registration screen of the mockup `frontend/design/03 — Вход.png`.
 *
 * The form calls `POST /login` or `POST /register`; after a successful registration it
 * signs the user in immediately, so the new account lands on the fridge without a second
 * visit to the login page. A 401 is shown as a readable message, not as a raw API error.
 */
export default function LoginPage({ mode = 'login' }: LoginPageProps) {
  const isRegister = mode === 'register';
  const { login, register } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (isRegister) {
        await register(username.trim(), email.trim(), password);
      } else {
        await login(email, password);
      }
      const state = location.state as LoginLocationState | null;
      navigate(state?.from ?? ROUTES.fridge, { replace: true });
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 401 && !isRegister) {
        setError('Неверный email или пароль');
      } else if (
        cause instanceof ApiError &&
        cause.status === 400 &&
        /already exists/i.test(cause.message)
      ) {
        setError('Такой email или логин уже занят');
      } else {
        setError(cause instanceof Error ? cause.message : 'Не удалось выполнить запрос');
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className={styles.layout}>
      <section className={styles.hero} aria-label="О приложении">
        <img className={styles.heroImage} src={loginHero} alt="" />
        <div className={styles.heroOverlay} aria-hidden="true" />
        <div className={styles.heroContent}>
          <p className={styles.heroKicker}>
            <Leaf size={16} aria-hidden="true" />
            просто. вкусно. по-домашнему.
          </p>
          <p className={styles.heroTitle}>Готовьте из того, что уже есть</p>
          <p className={styles.heroText}>
            Любимые продукты, новые сочетания и маленькая радость от домашнего ужина.
          </p>
        </div>
      </section>

      <section className={styles.panel} aria-labelledby="auth-title">
        <p className={styles.eyebrow}>{isRegister ? 'Начнём' : 'Рады вас видеть'}</p>
        <h1 id="auth-title" className={styles.title}>
          {isRegister ? 'Создайте аккаунт' : 'С возвращением!'}
        </h1>
        <p className={styles.subtitle}>
          {isRegister
            ? 'Пара полей, и можно собирать рецепты из того, что уже есть в холодильнике.'
            : 'Войдите, чтобы вернуться к своему холодильнику и любимым рецептам.'}
        </p>

        <form className={styles.form} onSubmit={handleSubmit}>
          {isRegister ? (
            <TextField
              id="username"
              name="username"
              label="Логин"
              autoComplete="username"
              placeholder="anna"
              maxLength={80}
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              required
            />
          ) : null}
          <TextField
            id="email"
            name="email"
            label="Email"
            type="email"
            autoComplete="email"
            placeholder="anna@example.com"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
          <PasswordField
            id="password"
            name="password"
            label="Пароль"
            autoComplete={isRegister ? 'new-password' : 'current-password'}
            placeholder="••••••••"
            minLength={isRegister ? 8 : undefined}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
          />
          {error ? (
            <p className={styles.error} role="alert">
              {error}
            </p>
          ) : null}
          <Button type="submit" fullWidth disabled={submitting} icon={<ArrowRight size={18} />}>
            {submitting
              ? isRegister
                ? 'Создаём…'
                : 'Входим…'
              : isRegister
                ? 'Создать аккаунт'
                : 'Войти'}
          </Button>
        </form>

        <p className={styles.signup}>
          {isRegister ? 'Уже есть аккаунт? ' : 'Ещё нет аккаунта? '}
          <Link className={styles.signupLink} to={isRegister ? ROUTES.login : ROUTES.register}>
            {isRegister ? 'Войти' : 'Создать аккаунт'}
          </Link>
        </p>

        <hr className={styles.divider} />

        <p className={styles.note}>
          <Leaf size={16} aria-hidden="true" />
          Вдохновение для вашей повседневной кухни
        </p>
      </section>
    </div>
  );
}
