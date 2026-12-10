import { ArrowRight, ChevronDown } from 'lucide-react';
import { Link, NavLink, useLocation } from 'react-router-dom';

import { ROUTES } from '../../app/routes';
import { useAuth } from '../../auth/AuthContext';
import Logo from '../brand/Logo';
import styles from './SiteHeader.module.css';

export type HeaderVariant = 'auth' | 'app';

interface SiteHeaderProps {
  variant: HeaderVariant;
}

/**
 * Header of both frames. Every navigation item is a real link now (fridge, search,
 * recommendations, favourites, preference profile); the active pill is driven by the
 * current address (`aria-current` of `NavLink`).
 */
export default function SiteHeader({ variant }: SiteHeaderProps) {
  const { email, logout } = useAuth();
  const { pathname } = useLocation();
  const isRegister = pathname === ROUTES.register;
  const displayName = email ?? 'Аккаунт';
  const initials = email ? email.slice(0, 2).toUpperCase() : 'АК';

  return (
    <header className={styles.header} data-variant={variant}>
      <div className={styles.inner}>
        <Logo />
        {variant === 'auth' ? (
          <p className={styles.authAction}>
            <span className={styles.authQuestion}>
              {isRegister ? 'Уже есть аккаунт?' : 'Впервые здесь?'}
            </span>
            <Link to={isRegister ? ROUTES.login : ROUTES.register} className={styles.authLink}>
              {isRegister ? 'Войти' : 'Создать аккаунт'}
              <ArrowRight size={16} aria-hidden="true" />
            </Link>
          </p>
        ) : (
          <>
            <nav className={styles.nav} aria-label="Основная навигация">
              <NavLink to={ROUTES.fridge} className={styles.navItem}>
                Мой холодильник
              </NavLink>
              <NavLink to={ROUTES.search} className={styles.navItem}>
                Поиск
              </NavLink>
              <NavLink to={ROUTES.recommendations} className={styles.navItem}>
                Рекомендации
              </NavLink>
              <NavLink to={ROUTES.preferences} className={styles.navItem}>
                Предпочтения
              </NavLink>
              <NavLink to={ROUTES.favorites} className={styles.navItem}>
                Избранное
              </NavLink>
              <NavLink to={ROUTES.myRecipes} className={styles.navItem}>
                Мои рецепты
              </NavLink>
            </nav>
            <div className={styles.user}>
              <span className={styles.userName} title={displayName}>
                {displayName}
              </span>
              <button
                type="button"
                className={styles.userButton}
                onClick={logout}
                aria-label="Выйти"
                title="Выйти"
              >
                <span className={styles.avatar} aria-hidden="true">
                  {initials}
                </span>
                <ChevronDown size={16} aria-hidden="true" />
              </button>
            </div>
          </>
        )}
      </div>
    </header>
  );
}
