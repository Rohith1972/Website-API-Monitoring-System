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
  it('shows How it works, Login, and Sign up buttons for guests', async () => {
    authApi.refresh.mockRejectedValueOnce(new Error('No session'));

    render(
      <MemoryRouter>
        <AuthProvider>
          <Landing />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(screen.getByText(/start monitoring in 3 simple steps/i)).toBeInTheDocument();
    await waitFor(() => {
      const loginLinks = screen.getAllByRole('link', { name: /^login$/i });
      const signupLinks = screen.getAllByRole('link', { name: /^sign up$/i });
      expect(loginLinks.length).toBeGreaterThanOrEqual(2);
      expect(signupLinks.length).toBeGreaterThanOrEqual(2);
      expect(loginLinks[0]).toHaveAttribute('href', '/login');
      expect(signupLinks[0]).toHaveAttribute('href', '/register');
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
      const dashLinks = screen.getAllByRole('link', { name: /go to dashboard/i });
      expect(dashLinks[0]).toHaveAttribute('href', '/dashboard');
    });
  });
});
