import React, { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Mail } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { warmUpBackend } from '../api/client';
import { getAuthErrorInfo } from '../lib/authErrors';
import { AuthLayout } from '../components/auth/AuthLayout';
import { AuthCard } from '../components/auth/AuthCard';
import { AuthInput } from '../components/auth/AuthInput';
import { PasswordInput } from '../components/auth/PasswordInput';
import { AuthSubmitButton } from '../components/auth/AuthSubmitButton';
import { AuthErrorMessage } from '../components/auth/AuthErrorMessage';
import { GoogleSignInButton } from '../components/auth/GoogleSignInButton';
import { getGoogleAuthErrorMessage, signInWithGooglePopup } from '../lib/firebase';

export const Login = () => {
  const { register, handleSubmit, formState: { errors } } = useForm();
  const { login, googleSignIn } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [errorInfo, setErrorInfo] = useState(null);
  const [loading, setLoading] = useState(false);

  const isExpired = new URLSearchParams(location.search).get('expired') === '1';
  const from = location.state?.from?.pathname || '/dashboard';

  useEffect(() => {
    warmUpBackend();
  }, []);

  const onSubmit = async (data) => {
    if (loading) return;
    setErrorInfo(null);
    setLoading(true);
    try {
      const user = await login(data.email.trim(), data.password);
      if (user.role === 'admin') {
        navigate('/admin');
      } else {
        navigate(from, { replace: true });
      }
    } catch (err) {
      setErrorInfo(getAuthErrorInfo(err, 'Authentication failed. Please verify your credentials.'));
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleClick = async () => {
    if (loading) return;
    setErrorInfo(null);
    setLoading(true);
    try {
      const googleIdToken = await signInWithGooglePopup();
      const user = await googleSignIn(googleIdToken);
      if (user.role === 'admin') {
        navigate('/admin');
      } else {
        navigate(from, { replace: true });
      }
    } catch (err) {
      setErrorInfo({
        message: getGoogleAuthErrorMessage(err),
        variant: 'error',
        retryable: false,
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout>
      <AuthCard
        title="Welcome back"
        subtitle="Sign in to access your manuscripts, editorial feedback, and deliverables."
        footer={
          <>
            <p className="text-xs text-slate-500">
              Don&apos;t have an author account?{' '}
              <Link to="/register" className="font-semibold text-brand-600 hover:text-brand-700">
                Create account
              </Link>
            </p>
            <p className="text-[11px] text-slate-500">
              <Link to="/privacy" className="hover:underline">Privacy Policy</Link>
              {' • '}
              <Link to="/terms" className="hover:underline">Terms of Service</Link>
            </p>
          </>
        }
      >
        {isExpired && !errorInfo && (
          <AuthErrorMessage
            variant="warning"
            message="Your session has expired. Please sign in again to continue."
          />
        )}

        <AuthErrorMessage
          message={errorInfo?.message}
          variant={errorInfo?.variant}
          onRetry={errorInfo?.retryable ? () => handleSubmit(onSubmit)() : undefined}
        />

        <form
          className="space-y-4"
          onSubmit={handleSubmit(onSubmit)}
          onChange={() => errorInfo && setErrorInfo(null)}
          noValidate
        >
          <AuthInput
            id="login-email"
            label="Email address"
            type="email"
            icon={Mail}
            autoComplete="email"
            placeholder="author@university.edu"
            error={errors.email?.message}
            {...register('email', {
              required: 'Email address is required',
              pattern: {
                value: /^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$/i,
                message: 'Please provide a valid email address',
              },
            })}
          />

          <PasswordInput
            id="login-password"
            label="Password"
            autoComplete="current-password"
            placeholder="••••••••"
            error={errors.password?.message}
            rightSlot={
              <Link
                to="/forgot-password"
                className="text-xs font-semibold text-brand-600 hover:text-brand-700"
              >
                Forgot password?
              </Link>
            }
            {...register('password', {
              required: 'Password is required',
              minLength: {
                value: 6,
                message: 'Password must be at least 6 characters',
              },
            })}
          />

          <div className="pt-1">
            <AuthSubmitButton loading={loading} loadingText="Signing in...">
              Sign in
            </AuthSubmitButton>
          </div>
        </form>

        <div className="relative flex items-center py-1">
          <div className="flex-grow border-t border-slate-200" />
          <span className="flex-shrink mx-3 text-[11px] uppercase tracking-wider text-slate-500">or</span>
          <div className="flex-grow border-t border-slate-200" />
        </div>

        <GoogleSignInButton onClick={handleGoogleClick} disabled={loading} />
      </AuthCard>
    </AuthLayout>
  );
};
