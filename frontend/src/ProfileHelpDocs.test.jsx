import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react';
import React from 'react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { ProfileAvatar, getEmailInitials } from './components/ProfileAvatar';
import { Navbar } from './components/Navbar';
import { HelpCenter } from './pages/HelpCenter';
import { Documentation } from './pages/Documentation';
import { useAuth } from './context/AuthContext';
import { commercialApi } from './api/commercial';
import { requestsApi } from './api/requests';

vi.mock('./context/AuthContext', () => ({
  useAuth: vi.fn(),
}));

vi.mock('./api/commercial', () => ({
  commercialApi: {
    listMyTickets: vi.fn(),
    createTicket: vi.fn(),
    listTickets: vi.fn(),
    replyTicket: vi.fn(),
  },
}));

vi.mock('./api/requests', () => ({
  requestsApi: {
    getMyRequests: vi.fn(),
  },
}));

describe('Profile Avatar, Dropdown, Help Center & Documentation', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    cleanup();
  });

  it('ProfileAvatar computes exact email initials and safe fallback', () => {
    expect(getEmailInitials('jthakre62@gmail.com')).toBe('JT');
    expect(getEmailInitials('researcher@gmail.com')).toBe('RE');
    expect(getEmailInitials('admin@marginly.com')).toBe('AD');
    expect(getEmailInitials('')).toBe('U');

    render(<ProfileAvatar email="researcher@gmail.com" />);
    expect(screen.getByText('RE')).toBeTruthy();
  });

  it('Navbar hides username/email/standalone logout, toggles dropdown, closes on Escape/outside click, and logs out', async () => {
    const logoutMock = vi.fn().mockResolvedValue(undefined);
    useAuth.mockReturnValue({
      user: { id: 1, name: 'Dr. Alice', email: 'jthakre62@gmail.com', role: 'admin', email_verified: true },
      isAdmin: true,
      logout: logoutMock,
    });

    render(
      <MemoryRouter initialEntries={['/dashboard']}>
        <Navbar />
        <Routes>
          <Route path="/dashboard" element={<div>Outside Area</div>} />
          <Route path="/login" element={<div>Login Page</div>} />
        </Routes>
      </MemoryRouter>
    );

    // Username, standalone logout icon, and permanent email are not shown in header
    expect(screen.queryByText('Dr. Alice')).toBeNull();
    expect(screen.queryByTitle('Sign Out')).toBeNull();
    expect(screen.queryByText('jthakre62@gmail.com')).toBeNull();

    // Open dropdown via avatar button
    const avatarBtn = screen.getAllByRole('button', { name: 'Open account menu' })[0];
    expect(avatarBtn.textContent).toBe('JT');
    fireEvent.click(avatarBtn);

    expect(screen.getByText('Signed in as')).toBeTruthy();
    expect(screen.getByText('jthakre62@gmail.com')).toBeTruthy();
    expect(screen.getByText('Administrator')).toBeTruthy();
    expect(screen.getByRole('menuitem', { name: /Help & Support/i })).toBeTruthy();
    expect(screen.getByRole('menuitem', { name: /Documentation/i })).toBeTruthy();

    // Escape closes dropdown
    fireEvent.keyDown(document, { key: 'Escape' });
    expect(screen.queryByRole('menu')).toBeNull();

    // Outside click closes dropdown
    fireEvent.click(avatarBtn);
    expect(screen.getByRole('menu')).toBeTruthy();
    fireEvent.mouseDown(screen.getByText('Outside Area'));
    expect(screen.queryByRole('menu')).toBeNull();

    // Log out calls logout() and redirects to /login
    fireEvent.click(avatarBtn);
    fireEvent.click(screen.getByRole('menuitem', { name: /Log out/i }));
    await waitFor(() => {
      expect(logoutMock).toHaveBeenCalledTimes(1);
      expect(screen.getByText('Login Page')).toBeTruthy();
    });
  });

  it('HelpCenter searches FAQs, submits support tickets, renders history, and handles admin replies', async () => {
    useAuth.mockReturnValue({
      user: { id: 1, email: 'jthakre62@gmail.com', role: 'admin' },
      isAdmin: true,
    });
    requestsApi.getMyRequests.mockResolvedValue([
      { id: 10, order_ref: 'MRG-2026-ABC123', title: 'Sample Paper' },
    ]);
    commercialApi.listMyTickets.mockResolvedValue([
      {
        id: 101,
        subject: '[Payments & UTR Verification] UTR check',
        message: 'Waiting for verification',
        status: 'open',
        admin_reply: null,
        created_at: '2026-12-09T10:00:00Z',
      },
    ]);
    commercialApi.listTickets.mockResolvedValue([
      {
        id: 101,
        subject: '[Payments & UTR Verification] UTR check',
        message: 'Waiting for verification',
        status: 'open',
        admin_reply: null,
        created_at: '2026-12-09T10:00:00Z',
      },
    ]);
    commercialApi.createTicket.mockResolvedValue({
      id: 102,
      subject: '[Technical Issue] Timeout on upload',
      message: 'Timed out after 120s',
      status: 'open',
      admin_reply: null,
      created_at: '2026-12-09T11:00:00Z',
    });
    commercialApi.replyTicket.mockResolvedValue({
      id: 101,
      subject: '[Payments & UTR Verification] UTR check',
      message: 'Waiting for verification',
      status: 'replied',
      admin_reply: 'Verified in bank log.',
      created_at: '2026-12-09T10:00:00Z',
    });

    render(
      <MemoryRouter initialEntries={['/help']}>
        <HelpCenter />
      </MemoryRouter>
    );

    expect(screen.getByText('How can we help you?')).toBeTruthy();

    await waitFor(() => {
      expect(screen.getByText('UTR check')).toBeTruthy();
    });

    // Search FAQs
    fireEvent.change(screen.getByLabelText('Search help articles and FAQs'), {
      target: { value: 'watermarked preview' },
    });
    expect(screen.getByText('How do I view a watermarked preview?')).toBeTruthy();

    // Submit support ticket
    fireEvent.change(screen.getByLabelText('Issue Category'), { target: { value: 'Technical Issue' } });
    fireEvent.change(screen.getByLabelText('Subject *'), { target: { value: 'Timeout on upload' } });
    fireEvent.change(screen.getByLabelText('Description *'), { target: { value: 'Timed out after 120s' } });
    fireEvent.click(screen.getByRole('button', { name: /Submit Support Ticket/i }));

    await waitFor(() => {
      expect(commercialApi.createTicket).toHaveBeenCalledWith({
        subject: '[Technical Issue] Timeout on upload',
        message: 'Timed out after 120s',
        request_id: null,
      });
      expect(screen.getByText(/Support ticket #102 submitted successfully/i)).toBeTruthy();
    });

    // Admin reply on ticket #101
    fireEvent.change(screen.getByLabelText('Reply to ticket 101'), { target: { value: 'Verified in bank log.' } });
    fireEvent.click(screen.getByRole('button', { name: 'Send reply to ticket 101' }));
    await waitFor(() => {
      expect(commercialApi.replyTicket).toHaveBeenCalledWith(101, {
        reply: 'Verified in bank log.',
        status: 'replied',
      });
      expect(screen.getAllByText(/Verified in bank log\./i).length).toBeGreaterThanOrEqual(1);
    });
  });

  it('Documentation searches modules and isolates admin-only documentation', async () => {
    useAuth.mockReturnValue({
      user: { id: 2, email: 'author@uni.edu', role: 'user' },
      isAdmin: false,
    });

    const { rerender } = render(
      <MemoryRouter initialEntries={['/documentation']}>
        <Documentation />
      </MemoryRouter>
    );

    expect(screen.getByText('Marginly Documentation')).toBeTruthy();
    expect(screen.queryByText(/Module 10 — Administrator Operations/i)).toBeNull();

    // Debounced search filters articles
    fireEvent.change(screen.getByLabelText('Search documentation'), { target: { value: 'RequestStatus' } });
    await waitFor(() => {
      expect(screen.getByText(/Module 4 — Editorial Workflow/i)).toBeTruthy();
    });

    // Admin sees Module 10
    useAuth.mockReturnValue({
      user: { id: 1, email: 'jthakre62@gmail.com', role: 'admin' },
      isAdmin: true,
    });
    rerender(
      <MemoryRouter initialEntries={['/documentation']}>
        <Documentation />
      </MemoryRouter>
    );
    expect(screen.getByText(/Module 10 — Administrator Operations/i)).toBeTruthy();
  });
});
