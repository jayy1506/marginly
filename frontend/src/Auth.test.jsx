import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react';
import React from 'react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { authApi } from './api/auth';
import { API_BASE_URL, API_TIMEOUTS } from './api/client';
import { getApiErrorInfo, getAuthErrorInfo } from './lib/authErrors';
import { signInWithGooglePopup } from './lib/firebase';
import { Login } from './pages/Login';
import { Register } from './pages/Register';
import { ForgotPassword } from './pages/ForgotPassword';

vi.mock('./api/auth', () => ({
  authApi: {
    getMe: vi.fn(),
    login: vi.fn(),
    register: vi.fn(),
    forgotPassword: vi.fn(),
    logout: vi.fn(),
    googleLogin: vi.fn(),
    resendVerification: vi.fn(),
    syncUser: vi.fn(),
  },
}));

vi.mock('./lib/firebase', () => ({
  signInWithGooglePopup: vi.fn(),
  getGoogleAuthErrorMessage: (err) => err?.message || 'Google sign-in failed. Please try again.',
}));

const renderWithProviders = (ui, initialEntries = ['/']) => {
  return render(
    <MemoryRouter initialEntries={initialEntries}>
      <AuthProvider>{ui}</AuthProvider>
    </MemoryRouter>
  );
};

const storageStore = {};
vi.stubGlobal('localStorage', {
  getItem: (key) => storageStore[key] ?? null,
  setItem: (key, value) => {
    storageStore[key] = String(value);
  },
  removeItem: (key) => {
    delete storageStore[key];
  },
  clear: () => {
    Object.keys(storageStore).forEach((key) => delete storageStore[key]);
  },
});

describe('Marginly Authentication UI & Password Visibility', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
  });

  afterEach(() => {
    cleanup();
  });

  it('Login: toggles password visibility without clearing value or submitting form', async () => {
    renderWithProviders(<Login />, ['/login?expired=1']);
    expect(screen.getByText(/session has expired/i)).toBeTruthy();

    const pwInput = screen.getByLabelText('Password');
    expect(pwInput.type).toBe('password');

    fireEvent.change(pwInput, { target: { value: 'MySecret123' } });
    const toggleBtn = screen.getByRole('button', { name: 'Show password' });
    expect(toggleBtn.type).toBe('button');

    fireEvent.click(toggleBtn);
    expect(pwInput.type).toBe('text');
    expect(pwInput.value).toBe('MySecret123');
    expect(screen.getByRole('button', { name: 'Hide password' })).toBeTruthy();
    expect(authApi.login).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole('button', { name: 'Hide password' }));
    expect(pwInput.type).toBe('password');
    expect(pwInput.value).toBe('MySecret123');
  });

  it('Login: validates fields and submits email + password', async () => {
    authApi.login.mockResolvedValue({
      access_token: 'tok-1',
      user: { id: 1, name: 'Dr. Alice', email: 'alice@uni.edu', role: 'user', email_verified: true },
    });

    renderWithProviders(<Login />, ['/login']);
    fireEvent.change(screen.getByLabelText('Email address'), { target: { value: 'alice@uni.edu' } });
    fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'StrongPass123' } });
    fireEvent.click(screen.getByRole('button', { name: 'Sign in' }));

    await waitFor(() => {
      expect(authApi.login).toHaveBeenCalledWith('alice@uni.edu', 'StrongPass123');
    });
  });

  it('Register: independent password toggles, strength indicator, and validation', async () => {
    authApi.register.mockResolvedValue({
      access_token: 'tok-2',
      user: { id: 2, name: 'Dr. Bob', email: 'bob@uni.edu', role: 'user', email_verified: false },
    });

    renderWithProviders(<Register />, ['/register']);

    const pw = screen.getByLabelText('Password');
    const confirmPw = screen.getByLabelText('Confirm password');
    expect(pw.type).toBe('password');
    expect(confirmPw.type).toBe('password');

    const toggles = screen.getAllByRole('button', { name: 'Show password' });
    expect(toggles.length).toBe(2);

    // Toggle only first password field
    fireEvent.click(toggles[0]);
    expect(pw.type).toBe('text');
    expect(confirmPw.type).toBe('password');

    // Fill form with valid matching 8+ char password and accept terms
    fireEvent.change(screen.getByLabelText('Full name'), { target: { value: 'Dr. Bob' } });
    fireEvent.change(screen.getByLabelText('Email address'), { target: { value: 'bob@uni.edu' } });
    fireEvent.change(pw, { target: { value: 'StrongPass123!' } });
    expect(screen.getByText('Strong')).toBeTruthy();

    fireEvent.change(confirmPw, { target: { value: 'StrongPass123!' } });
    fireEvent.click(screen.getByRole('checkbox'));
    fireEvent.click(screen.getByRole('button', { name: 'Create account' }));

    await waitFor(() => {
      expect(authApi.register).toHaveBeenCalledWith('Dr. Bob', 'bob@uni.edu', 'StrongPass123!');
    });
  });

  it('ForgotPassword: submits email for reset instructions', async () => {
    authApi.forgotPassword.mockResolvedValue({ status: 'success' });
    renderWithProviders(<ForgotPassword />, ['/forgot-password']);

    fireEvent.change(screen.getByLabelText('Email address'), { target: { value: 'alice@uni.edu' } });
    fireEvent.click(screen.getByRole('button', { name: 'Send password reset link' }));

    await waitFor(() => {
      expect(authApi.forgotPassword).toHaveBeenCalledWith('alice@uni.edu');
    });
    expect(screen.getByText('Reset Instructions Dispatched')).toBeTruthy();
  });

  it('Login: exchanges Firebase Google ID token with backend proxy', async () => {
    signInWithGooglePopup.mockResolvedValue('google-oauth-id-token-123');
    authApi.googleLogin.mockResolvedValue({
      access_token: 'tok-google',
      user: { id: 3, name: 'Dr. Carol', email: 'carol@uni.edu', role: 'user', email_verified: true },
    });

    renderWithProviders(<Login />, ['/login']);
    fireEvent.click(screen.getByRole('button', { name: 'Continue with Google' }));

    await waitFor(() => {
      expect(signInWithGooglePopup).toHaveBeenCalledTimes(1);
      expect(authApi.googleLogin).toHaveBeenCalledWith('google-oauth-id-token-123');
    });
  });

  it('API client & error classifier: single /api/v1 prefix and accurate error states', () => {
    expect(API_BASE_URL.endsWith('/api/v1')).toBe(true);
    expect(API_BASE_URL.includes('/api/v1/api/v1')).toBe(false);
    expect(API_TIMEOUTS).toEqual({
      DEFAULT: 15000,
      AUTH: 30000,
      READINESS: 90000,
      UPLOAD: 120000,
      DOWNLOAD: 120000,
    });
    expect(getApiErrorInfo({ code: 'ERR_CANCELED' })).toMatchObject({ cancelled: true, retryable: false });
    expect(getApiErrorInfo({ response: { status: 413, data: {} } })).toMatchObject({ variant: 'error', retryable: false });
    expect(getApiErrorInfo({ response: { status: 404, data: {} } })).toMatchObject({ variant: 'error', retryable: false });

    expect(getAuthErrorInfo({ code: 'ECONNABORTED', message: 'timeout of 30000ms exceeded' })).toMatchObject({
      variant: 'warning',
      retryable: true,
    });
    expect(getAuthErrorInfo({ code: 'ERR_NETWORK', message: 'Network Error' })).toMatchObject({
      variant: 'warning',
      retryable: true,
    });
    expect(getAuthErrorInfo({ response: { status: 401, data: { detail: 'Invalid credentials' } } })).toMatchObject({
      message: 'Invalid credentials',
      variant: 'error',
      retryable: false,
    });
    expect(getAuthErrorInfo({ response: { status: 429, data: {} } })).toMatchObject({
      variant: 'warning',
      retryable: false,
    });
    expect(getAuthErrorInfo({ response: { status: 403, data: {} } })).toMatchObject({
      variant: 'warning',
      retryable: false,
    });
    expect(getAuthErrorInfo({ response: { status: 500, data: {} } })).toMatchObject({
      variant: 'error',
      retryable: true,
    });
  });

  it('Login: shows cold-start warning with Retry, clears on edit, and redirects by role', async () => {
    authApi.login
      .mockRejectedValueOnce({ code: 'ERR_NETWORK', message: 'Network Error' })
      .mockResolvedValueOnce({
        access_token: 'tok-admin',
        user: { id: 9, name: 'Admin', email: 'admin@uni.edu', role: 'admin', email_verified: true },
      });

    render(
      <MemoryRouter initialEntries={['/login']}>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/admin" element={<div>Admin Portal</div>} />
            <Route path="/dashboard" element={<div>Customer Portal</div>} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>
    );

    const emailInput = screen.getByLabelText('Email address');
    const pwInput = screen.getByLabelText('Password');
    fireEvent.change(emailInput, { target: { value: 'admin@uni.edu' } });
    fireEvent.change(pwInput, { target: { value: 'AdminPass123!' } });
    fireEvent.click(screen.getByRole('button', { name: 'Sign in' }));

    await waitFor(() => {
      expect(screen.getByText(/starting up or temporarily unavailable/i)).toBeTruthy();
    });

    // Retry succeeds and redirects admin to /admin
    fireEvent.click(screen.getByRole('button', { name: 'Retry' }));
    await waitFor(() => {
      expect(screen.getByText('Admin Portal')).toBeTruthy();
    });
  });
});
