import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate } from 'react-router-dom';
import { CheckCircle2, Mail, User } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { AuthLayout } from '../components/auth/AuthLayout';
import { AuthCard } from '../components/auth/AuthCard';
import { AuthInput } from '../components/auth/AuthInput';
import { PasswordInput } from '../components/auth/PasswordInput';
import { PasswordStrengthIndicator } from '../components/auth/PasswordStrengthIndicator';
import { AuthSubmitButton } from '../components/auth/AuthSubmitButton';
import { AuthErrorMessage } from '../components/auth/AuthErrorMessage';
import { GoogleSignInButton } from '../components/auth/GoogleSignInButton';
import { getGoogleAuthErrorMessage, signInWithGooglePopup } from '../lib/firebase';
import { getAuthErrorInfo } from '../lib/authErrors';

export const Register = () => {
  const { register, handleSubmit, watch, formState: { errors } } = useForm();
  const { register: signup, googleSignIn } = useAuth();
  const navigate = useNavigate();
  const [errorInfo, setErrorInfo] = useState(null);
  const [loading, setLoading] = useState(false);
  const [registeredSuccess, setRegisteredSuccess] = useState(false);

  const password = watch('password', '');

  const onSubmit = async (data) => {
    if (loading) return;
    setErrorInfo(null);
    setLoading(true);
    try {
      await signup(data.name.trim(), data.email.trim(), data.password);
      setRegisteredSuccess(true);
      setTimeout(() => {
        navigate('/dashboard');
      }, 2500);
    } catch (err) {
      setErrorInfo(getAuthErrorInfo(err, 'Registration failed. Please try again.'));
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
        navigate('/dashboard');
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
        title="Create your account"
        subtitle="Set up your researcher portal for confidential manuscript editing and review."
        footer={
          <p className="text-xs text-slate-500">
            Already have an account?{' '}
            <Link to="/login" className="font-semibold text-brand-600 hover:text-brand-700">
              Sign in
            </Link>
          </p>
        }
      >
        <AuthErrorMessage
          message={errorInfo?.message}
          variant={errorInfo?.variant}
          onRetry={errorInfo?.retryable ? () => handleSubmit(onSubmit)() : undefined}
        />

        {registeredSuccess ? (
          <div className="p-5 bg-brand-50 border border-brand-200 text-slate-900 rounded-xl text-center space-y-2.5" role="status">
            <CheckCircle2 className="w-8 h-8 text-brand-600 mx-auto" />
            <p className="font-bold text-sm">Account Created Successfully</p>
            <p className="text-xs text-slate-600">
              A verification email has been dispatched to your inbox. Please verify your email before submitting a manuscript. Redirecting to your dashboard...
            </p>
          </div>
        ) : (
          <>
            <form
              className="space-y-4"
              onSubmit={handleSubmit(onSubmit)}
              onChange={() => errorInfo && setErrorInfo(null)}
              noValidate
            >
              <AuthInput
                id="register-name"
                label="Full name"
                type="text"
                icon={User}
                autoComplete="name"
                placeholder="Dr. Jane Doe"
                error={errors.name?.message}
                {...register('name', {
                  required: 'Full name is required',
                  minLength: {
                    value: 2,
                    message: 'Name must be at least 2 characters',
                  },
                  maxLength: {
                    value: 100,
                    message: 'Name must be under 100 characters',
                  },
                })}
              />

              <AuthInput
                id="register-email"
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

              <div>
                <PasswordInput
                  id="register-password"
                  label="Password"
                  autoComplete="new-password"
                  placeholder="••••••••"
                  error={errors.password?.message}
                  {...register('password', {
                    required: 'Password is required',
                    minLength: {
                      value: 8,
                      message: 'Password must be at least 8 characters',
                    },
                    maxLength: {
                      value: 128,
                      message: 'Password must be 128 characters or fewer',
                    },
                  })}
                />
                <PasswordStrengthIndicator password={password} />
              </div>

              <PasswordInput
                id="register-confirm-password"
                label="Confirm password"
                autoComplete="new-password"
                placeholder="••••••••"
                error={errors.confirmPassword?.message}
                {...register('confirmPassword', {
                  required: 'Please confirm your password',
                  validate: (value) => value === password || 'Passwords do not match',
                })}
              />

              <div className="space-y-1">
                <label className="flex items-start space-x-2.5 text-xs text-slate-600 cursor-pointer">
                  <input
                    type="checkbox"
                    className="mt-0.5 rounded border-slate-300 text-brand-600 focus:ring-brand-600"
                    {...register('acceptTerms', {
                      required: 'You must accept the Terms of Service and Privacy Policy',
                    })}
                  />
                  <span>
                    I agree to Marginly&apos;s{' '}
                    <Link to="/terms" className="font-semibold text-brand-600 hover:underline">Terms of Service</Link>
                    {' '}and{' '}
                    <Link to="/privacy" className="font-semibold text-brand-600 hover:underline">Privacy Policy</Link>.
                  </span>
                </label>
                {errors.acceptTerms && (
                  <p className="text-xs text-red-600" role="status">{errors.acceptTerms.message}</p>
                )}
              </div>

              <div className="pt-1">
                <AuthSubmitButton loading={loading} loadingText="Creating account...">
                  Create account
                </AuthSubmitButton>
              </div>
            </form>

            <div className="relative flex items-center py-1">
              <div className="flex-grow border-t border-slate-200" />
              <span className="flex-shrink mx-3 text-[11px] uppercase tracking-wider text-slate-500">or</span>
              <div className="flex-grow border-t border-slate-200" />
            </div>

            <GoogleSignInButton onClick={handleGoogleClick} disabled={loading} />
          </>
        )}
      </AuthCard>
    </AuthLayout>
  );
};
