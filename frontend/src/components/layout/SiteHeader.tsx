import { ArrowRight, ChevronDown, Menu, X } from 'lucide-react';
import { useState } from 'react';
import { Link, NavLink, useLocation } from 'react-router-dom';

import { ROUTES } from '../../app/routes';
import { useAuth } from '../../auth/AuthContext';
import Logo from '../brand/Logo';
import styles from './SiteHeader.module.css';

export type HeaderVariant = 'auth' | 'app';

interface SiteHeaderProps {
  variant: HeaderVariant;
}

const NAV_ITEMS = [
  { to: ROUTES.fridge, label: 'Мой холодильник' },
  { to: ROUTES.search, label: 'Поиск' },
  { to: ROUTES.recommendations, label: 'Рекомендации' },
  { to: ROUTES.preferences, label: 'Предпочтения' },
  { to: ROUTES.favorites, label: 'Избранное' },
  { to: ROUTES.myRecipes, label: 'Мои рецепты' },
] as const;

/**
 * Header of both frames. Every navigation item is a real link now (fridge, search,
 * recommendations, favourites, preference profile); the active pill is driven by the
 * current address (`aria-current` of `NavLink`).
 */
export default function SiteHeader({ variant }: SiteHeaderProps) {
  const { email, logout } = useAuth();
  const { pathname } = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);
  const isRegister = pathname === ROUTES.register;
  const closeMenu = () => setMenuOpen(false);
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
              {NAV_ITEMS.map((item) => (
                <NavLink key={item.to} to={item.to} className={styles.navItem}>
                  {item.label}
                </NavLink>
              ))}
            </nav>
            <button
              type="button"
              className={styles.menuButton}
              aria-label={menuOpen ? 'Закрыть меню' : 'Открыть меню'}
              aria-expanded={menuOpen}
              aria-controls="mobile-navigation"
              onClick={() => setMenuOpen((open) => !open)}
            >
              {menuOpen ? (
                <X size={22} aria-hidden="true" />
              ) : (
                <Menu size={22} aria-hidden="true" />
              )}
            </button>
            <div className={styles.user}>
              <span className={styles.userName} title={displayName}>
                {displayName}
              </span>
              <button
                type="button"
                className={styles.userButton}
                onClick={() => {
                  closeMenu();
                  logout();
                }}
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

      {variant === 'app' && menuOpen ? (
        <nav id="mobile-navigation" className={styles.mobileNav} aria-label="Мобильная навигация">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={styles.mobileNavItem}
              onClick={closeMenu}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      ) : null}
    </header>
  );
}
