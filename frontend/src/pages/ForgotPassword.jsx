import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, Mail } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { AuthLayout } from '../components/auth/AuthLayout';
import { AuthCard } from '../components/auth/AuthCard';
import { AuthInput } from '../components/auth/AuthInput';
import { AuthSubmitButton } from '../components/auth/AuthSubmitButton';
import { AuthErrorMessage } from '../components/auth/AuthErrorMessage';
import { getAuthErrorInfo } from '../lib/authErrors';

export const ForgotPassword = () => {
  const { register, handleSubmit, formState: { errors } } = useForm();
  const { resetPassword } = useAuth();
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [errorInfo, setErrorInfo] = useState(null);

  const onSubmit = async (data) => {
    if (loading) return;
    setErrorInfo(null);
    setLoading(true);
    try {
      await resetPassword(data.email.trim());
      setSuccess(true);
    } catch (err) {
      setErrorInfo(getAuthErrorInfo(err, 'Failed to dispatch password reset instructions.'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout>
      <AuthCard
        title="Reset your password"
        subtitle="Enter your registered academic email address to receive password reset instructions."
        footer={
          <Link
            to="/login"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-500 hover:text-slate-900 transition"
          >
            <ArrowLeft className="w-3.5 h-3.5" /> Back to Sign In
          </Link>
        }
      >
        <AuthErrorMessage
          message={errorInfo?.message}
          variant={errorInfo?.variant}
          onRetry={errorInfo?.retryable ? () => handleSubmit(onSubmit)() : undefined}
        />

        {success ? (
          <div className="p-5 bg-brand-50 border border-brand-200 text-slate-900 rounded-xl text-xs space-y-3 text-center" role="status">
            <CheckCircle2 className="w-8 h-8 text-brand-600 mx-auto" />
            <p className="font-bold text-sm">Reset Instructions Dispatched</p>
            <p className="text-slate-600">
              If an account exists with this email address, password reset instructions have been sent. Please check your inbox and spam folder.
            </p>
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 text-brand-600 hover:text-brand-700 font-semibold mt-2"
            >
              <ArrowLeft className="w-3.5 h-3.5" /> Return to Sign In
            </Link>
          </div>
        ) : (
          <form
            className="space-y-4"
            onSubmit={handleSubmit(onSubmit)}
            onChange={() => errorInfo && setErrorInfo(null)}
            noValidate
          >
            <AuthInput
              id="forgot-email"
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

            <AuthSubmitButton loading={loading} loadingText="Sending link...">
              Send password reset link
            </AuthSubmitButton>
          </form>
        )}
      </AuthCard>
    </AuthLayout>
  );
};
