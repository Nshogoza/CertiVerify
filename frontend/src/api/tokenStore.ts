/**
 * Access token lives only in memory (cleared on full page reload) to shrink
 * the window an XSS payload could read it. The refresh token is persisted to
 * localStorage so a reload doesn't force a re-login — the real tradeoff here
 * is that a production deployment would instead have the backend set the
 * refresh token as an httpOnly cookie (invisible to JS entirely), but this
 * backend returns both tokens in the JSON body, so localStorage is the
 * pragmatic choice for a pure SPA. See docs/SECURITY.md.
 */

const REFRESH_TOKEN_KEY = "certiverify.refresh_token";

let accessToken: string | null = null;

export const tokenStore = {
  getAccessToken: (): string | null => accessToken,
  setAccessToken: (token: string | null): void => {
    accessToken = token;
  },
  getRefreshToken: (): string | null => localStorage.getItem(REFRESH_TOKEN_KEY),
  setRefreshToken: (token: string | null): void => {
    if (token) {
      localStorage.setItem(REFRESH_TOKEN_KEY, token);
    } else {
      localStorage.removeItem(REFRESH_TOKEN_KEY);
    }
  },
  clear: (): void => {
    accessToken = null;
    localStorage.removeItem(REFRESH_TOKEN_KEY);
  },
};
