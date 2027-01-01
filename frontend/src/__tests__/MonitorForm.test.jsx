import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import MonitorForm from '../components/forms/MonitorForm';

describe('MonitorForm validation and submission', () => {
  it('submits valid website monitor payload', async () => {
    const onSubmit = vi.fn();
    render(<MonitorForm onSubmit={onSubmit} />);

    fireEvent.change(screen.getByLabelText(/monitor name/i), {
      target: { value: 'Marketing Site' },
    });
    fireEvent.change(screen.getByLabelText(/target url/i), {
      target: { value: 'https://example.com' },
    });
    fireEvent.click(screen.getByRole('button', { name: /save monitor/i }));

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledTimes(1);
    });
    expect(onSubmit.mock.calls[0][0]).toMatchObject({
      name: 'Marketing Site',
      type: 'WEBSITE',
      url: 'https://example.com',
      http_method: 'GET',
      expected_status_code: 200,
    });
  });

  it('shows validation error for invalid URL', async () => {
    const onSubmit = vi.fn();
    render(<MonitorForm onSubmit={onSubmit} />);

    fireEvent.change(screen.getByLabelText(/monitor name/i), {
      target: { value: 'Broken Site' },
    });
    fireEvent.change(screen.getByLabelText(/target url/i), {
      target: { value: 'not-a-url' },
    });
    fireEvent.click(screen.getByRole('button', { name: /save monitor/i }));

    await waitFor(() => {
      expect(screen.getByText(/enter a valid url/i)).toBeInTheDocument();
    });
    expect(onSubmit).not.toHaveBeenCalled();
  });
});
