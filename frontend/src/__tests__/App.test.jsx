import { render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import axiosClient from '../api/axiosClient';
import App from '../App';

vi.mock('../api/axiosClient', () => ({
  default: {
    get: vi.fn(),
  },
}));

describe('App setup shell', () => {
  it('renders MonitorPulse branding and shows API Online when health succeeds', async () => {
    axiosClient.get.mockResolvedValueOnce({
      data: {
        status: 'ok',
        service: 'MonitorPulse',
        version: '0.2.0',
        environment: 'development',
      },
    });

    render(<App />);

    expect(screen.getByText('MonitorPulse')).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText('API Online')).toBeInTheDocument();
    });
  });

  it('shows API Unreachable when backend health fails', async () => {
    axiosClient.get.mockRejectedValueOnce(new Error('Network Error'));

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('API Unreachable')).toBeInTheDocument();
    });
  });
});
