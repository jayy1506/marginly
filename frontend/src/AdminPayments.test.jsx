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
    getPaymentSummary: vi.fn(),
    refreshPaymentStatus: vi.fn(),
    refundPayment: vi.fn(),
    getAuditLogs: vi.fn(),
    getSettings: vi.fn(),
  },
}));

describe('AdminDashboard Payment Management (Razorpay)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    adminApi.getRequests.mockResolvedValue([]);
    adminApi.getPaymentSummary.mockResolvedValue({
      total_captured_paise: 100000,
      successful_count: 1,
      pending_count: 0,
      failed_count: 0,
      refunded_paise: 0,
      gateway_charges_paise: 236,
      net_settlement_paise: 99764,
      outstanding_paise: 0,
    });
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

    fireEvent.click(screen.getByText('Payment Management'));

    await waitFor(() => {
      expect(screen.getByRole('alert').textContent).toContain('Payment queue unavailable');
    });
    expect(screen.getByText('Retry')).toBeTruthy();
  });

  it('renders Razorpay payment metrics, order/payment IDs, and requires confirmation in Refund modal', async () => {
    adminApi.getPayments.mockResolvedValue([
      {
        id: 10,
        request_id: 42,
        order_ref: 'MRG-2026-TEST1',
        customer_name: 'Dr. Jane Doe',
        customer_username: 'jane',
        customer_email: 'jane@university.edu',
        is_legacy: false,
        razorpay_order_id: 'order_Test123',
        razorpay_payment_id: 'pay_Test456',
        payment_method: 'upi',
        expected_amount: 1000,
        amount: 1000,
        received_amount: 1000,
        outstanding_balance: 0,
        refund_amount_paise: 0,
        status: 'verified',
        created_at: '2026-12-09T10:00:00Z',
      },
    ]);
    adminApi.refundPayment.mockResolvedValueOnce({ id: 10, status: 'refunded' });

    render(
      <MemoryRouter>
        <AdminDashboard />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByText('Payment Management'));

    await waitFor(() => {
      expect(screen.getByText('order_Test123')).toBeTruthy();
    });
    expect(screen.getByText('jane')).toBeTruthy();
    expect(screen.getByText('jane@university.edu')).toBeTruthy();

    fireEvent.click(screen.getByText('Refund'));

    const confirmBtn = screen.getByText('Confirm Refund');
    expect(confirmBtn.disabled).toBe(true);

    fireEvent.change(screen.getByPlaceholderText('Reason for refund...'), {
      target: { value: 'Customer cancelled' },
    });
    fireEvent.click(screen.getByRole('checkbox'));
    expect(confirmBtn.disabled).toBe(false);

    fireEvent.click(confirmBtn);

    await waitFor(() => {
      expect(adminApi.refundPayment).toHaveBeenCalledWith(10, {
        reason: 'Customer cancelled',
        confirm_refund: true,
      });
    });
  });
});
