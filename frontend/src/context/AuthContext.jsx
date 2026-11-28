import React, { createContext, useContext, useState, useEffect } from 'react';
import { 
  auth, 
  googleProvider, 
  signInWithPopup, 
  signInWithEmailAndPassword, 
  createUserWithEmailAndPassword, 
  signOut,
  sendPasswordResetEmail,
  sendEmailVerification,
  updateProfile
} from '../firebase/config';
import { onAuthStateChanged } from 'firebase/auth';
import { authApi } from '../api/auth';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [firebaseUser, setFirebaseUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const syncBackendUser = async (fbUser) => {
    try {
      const idToken = await fbUser.getIdToken();
      localStorage.setItem('marginly_token', idToken);
      const profile = await authApi.getMe();
      setUser({
        ...profile,
        emailVerified: fbUser.emailVerified,
      });
      return profile;
    } catch (err) {
      console.error("Backend auth synchronization failed:", err);
      // Fallback local profile if backend is initializing
      setUser({
        id: 0,
        firebase_uid: fbUser.uid,
        name: fbUser.displayName || fbUser.email.split('@')[0],
        email: fbUser.email,
        role: 'user',
        emailVerified: fbUser.emailVerified,
      });
    }
  };

  useEffect(() => {
    const unsubscribe = onAuthStateChanged(auth, async (fbUser) => {
      setFirebaseUser(fbUser);
      if (fbUser) {
        await syncBackendUser(fbUser);
      } else {
        localStorage.removeItem('marginly_token');
        setUser(null);
      }
      setLoading(false);
    });

    return () => unsubscribe();
  }, []);

  const login = async (email, password) => {
    const cred = await signInWithEmailAndPassword(auth, email, password);
    const idToken = await cred.user.getIdToken();
    localStorage.setItem('marginly_token', idToken);
    return await syncBackendUser(cred.user);
  };

  const register = async (name, email, password) => {
    const cred = await createUserWithEmailAndPassword(auth, email, password);
    if (name) {
      try {
        await updateProfile(cred.user, { displayName: name });
      } catch (e) {
        console.warn("Could not update Firebase displayName:", e);
      }
    }
    // Send email verification link
    try {
      await sendEmailVerification(cred.user);
    } catch (e) {
      console.warn("Could not dispatch verification email:", e);
    }
    const idToken = await cred.user.getIdToken();
    localStorage.setItem('marginly_token', idToken);
    return await syncBackendUser(cred.user);
  };

  const loginWithGoogle = async () => {
    const cred = await signInWithPopup(auth, googleProvider);
    const idToken = await cred.user.getIdToken();
    localStorage.setItem('marginly_token', idToken);
    return await syncBackendUser(cred.user);
  };

  const logout = async () => {
    await signOut(auth);
    localStorage.removeItem('marginly_token');
    setUser(null);
    setFirebaseUser(null);
  };

  const resetPassword = async (email) => {
    return await sendPasswordResetEmail(auth, email);
  };

  const resendVerification = async () => {
    if (auth.currentUser) {
      return await sendEmailVerification(auth.currentUser);
    }
    throw new Error("No active user session found");
  };

  const refreshUser = async () => {
    if (auth.currentUser) {
      await auth.currentUser.reload();
      return await syncBackendUser(auth.currentUser);
    }
  };

  const isAdmin = user?.role === 'admin';
  const isEmailVerified = Boolean(user?.emailVerified || firebaseUser?.emailVerified);

  return (
    <AuthContext.Provider value={{
      user,
      firebaseUser,
      loading,
      isAdmin,
      isEmailVerified,
      login,
      register,
      loginWithGoogle,
      logout,
      resetPassword,
      resendVerification,
      refreshUser
    }}>
      {children}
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
