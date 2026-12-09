import React, { createContext, useContext, useState, useEffect } from 'react';
import { authApi } from '../api/auth';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  // Initialize session from stored token
  useEffect(() => {
    const initializeAuth = async () => {
      const token = localStorage.getItem('marginly_token') || localStorage.getItem('scholardesk_token');
      if (token) {
        try {
          const profile = await authApi.getMe();
          setUser(profile);
        } catch (err) {
          console.warn("Session expired or invalid, clearing credentials:", err);
          localStorage.removeItem('marginly_token');
          localStorage.removeItem('scholardesk_token');
          setUser(null);
        }
      }
      setLoading(false);
    };

    initializeAuth();
  }, []);

  const login = async (email, password) => {
    const res = await authApi.login(email, password);
    if (res.access_token) {
      localStorage.setItem('marginly_token', res.access_token);
    }
    setUser(res.user);
    return res.user;
  };

  const register = async (name, email, password) => {
    const res = await authApi.register(name, email, password);
    if (res.access_token) {
      localStorage.setItem('marginly_token', res.access_token);
    }
    setUser(res.user);
    return res.user;
  };

  const googleSignIn = async (idToken) => {
    const res = await authApi.googleLogin(idToken);
    if (res.access_token) {
      localStorage.setItem('marginly_token', res.access_token);
    }
    setUser(res.user);
    return res.user;
  };

  const resetPassword = async (email) => {
    return await authApi.forgotPassword(email);
  };

  const resendVerification = async () => {
    return await authApi.resendVerification();
  };

  const logout = async () => {
    try {
      await authApi.logout();
    } catch {
      // Best-effort server revocation
    }
    localStorage.removeItem('marginly_token');
    localStorage.removeItem('marginly_refresh_token');
    localStorage.removeItem('scholardesk_token');
    setUser(null);
  };

  const refreshUser = async () => {
    try {
      const profile = await authApi.getMe();
      setUser(profile);
      return profile;
    } catch (e) {
      console.warn("Could not refresh user profile:", e);
    }
  };

  const isAdmin = Boolean(user && user.role === 'admin');
  const isEmailVerified = Boolean(user && user.email_verified);

  const value = {
    user,
    loading,
    isAdmin,
    isEmailVerified,
    login,
    register,
    googleSignIn,
    resetPassword,
    resendVerification,
    logout,
    refreshUser,
  };

  return (
    <AuthContext.Provider value={value}>
      {!loading && children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
