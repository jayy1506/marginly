import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react';
import React from 'react';
import { MemoryRouter } from 'react-router-dom';
import { AdminDashboard } from './pages/AdminDashboard';
import { adminApi } from './api/admin';

vi.mock('./api/admin', () => ({
  adminApi: {
    getRequests: vi.fn(),
    getPayments: vi.fn(),
    verifyPayment: vi.fn(),
    rejectPayment: vi.fn(),
    getAuditLogs: vi.fn(),
    getSettings: vi.fn(),
  },
}));

describe('AdminDashboard Payment Reconciliation', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    adminApi.getRequests.mockResolvedValue([]);
  });

  afterEach(() => {
    cleanup();
  });

  it('displays visible error alert with Retry button when getPayments fails', async () => {
    adminApi.getPayments.mockRejectedValueOnce({
      response: { data: { detail: 'Payment queue unavailable' } },
    });

    render(
      <MemoryRouter>
        <AdminDashboard />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByText('UTR Payment Reconciliation'));

    await waitFor(() => {
      expect(screen.getByRole('alert').textContent).toContain('Payment queue unavailable');
    });
    expect(screen.getByText('Retry')).toBeTruthy();
  });

  it('renders UTR, expected/claimed/verified amounts, and requires bank statement confirmation in modal', async () => {
    adminApi.getPayments.mockResolvedValue([
      {
        id: 10,
        request_id: 42,
        order_ref: 'MRG-2026-TEST1',
        customer_name: 'Dr. Jane Doe',
        customer_email: 'jane@university.edu',
        utr: '123456789012',
        expected_amount: 1000,
        amount: 500,
        received_amount: 0,
        status: 'submitted',
        created_at: '2026-12-09T10:00:00Z',
        screenshot_url: null,
      },
    ]);
    adminApi.verifyPayment.mockResolvedValueOnce({
      id: 10,
      status: 'partially_paid',
      received_amount: 500,
      expected_amount: 1000,
    });

    render(
      <MemoryRouter>
        <AdminDashboard />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByText('UTR Payment Reconciliation'));

    await waitFor(() => {
      expect(screen.getByText('123456789012')).toBeTruthy();
    });
    expect(screen.getByText('Dr. Jane Doe')).toBeTruthy();
    expect(screen.getByText('jane@university.edu')).toBeTruthy();

    fireEvent.click(screen.getByText('Verify / Reconcile'));

    const submitBtn = screen.getByText(/Record Partial \/ Shortfall/i);
    expect(submitBtn.disabled).toBe(true);

    const checkbox = screen.getByRole('checkbox');
    fireEvent.click(checkbox);
    expect(submitBtn.disabled).toBe(false);

    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(adminApi.verifyPayment).toHaveBeenCalledWith(
        10,
        expect.objectContaining({
          actual_received_amount: 500,
          bank_statement_confirmed: true,
        })
      );
    });
  });
});
