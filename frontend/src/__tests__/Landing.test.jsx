import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import { authApi } from '../api/authApi';
import { AuthProvider } from '../context/AuthContext';
import Landing from '../pages/Landing';

vi.mock('../api/authApi', () => ({
  authApi: {
    refresh: vi.fn(),
    login: vi.fn(),
    register: vi.fn(),
    logout: vi.fn(),
    getMe: vi.fn(),
  },
}));

describe('Landing page', () => {
  it('shows marketing hero and Sign in / Start monitoring CTAs for guests', async () => {
    authApi.refresh.mockRejectedValueOnce(new Error('No session'));

    render(
      <MemoryRouter>
        <AuthProvider>
          <Landing />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(
      screen.getByText(/know when your services go down/i)
    ).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByRole('link', { name: /start monitoring/i })).toHaveAttribute(
        'href',
        '/register'
      );
    });
  });

  it('shows Go to Dashboard CTA for signed-in users', async () => {
    authApi.refresh.mockResolvedValueOnce({
      access_token: 'tok',
      user: { id: 1, email: 'a@b.com', full_name: 'Alice', role: 'USER' },
    });

    render(
      <MemoryRouter>
        <AuthProvider>
          <Landing />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('link', { name: /go to dashboard/i })).toHaveAttribute(
        'href',
        '/dashboard'
      );
    });
  });
});
