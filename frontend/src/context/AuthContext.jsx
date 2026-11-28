import React, { createContext, useContext, useState, useEffect } from 'react';
import { authApi } from '../api/auth';
import { 
  auth, 
  googleProvider, 
  signInWithEmailAndPassword, 
  createUserWithEmailAndPassword, 
  signInWithPopup, 
  signOut,
  updateProfile
} from '../firebase/config';

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('scholardesk_token') || null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const initializeAuth = async () => {
      const storedToken = localStorage.getItem('scholardesk_token');
      if (storedToken) {
        try {
          const userData = await authApi.getMe();
          setUser(userData);
        } catch (error) {
          console.error("Session restoration failed:", error);
          localStorage.removeItem('scholardesk_token');
          localStorage.removeItem('scholardesk_user');
          setToken(null);
          setUser(null);
        }
      }
      setLoading(false);
    };

    initializeAuth();
  }, []);

  const login = async (email, password) => {
    const userCredential = await signInWithEmailAndPassword(auth, email, password);
    const idToken = await userCredential.user.getIdToken();
    const data = await authApi.firebaseLogin(idToken);
    localStorage.setItem('scholardesk_token', data.access_token);
    localStorage.setItem('scholardesk_user', JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const register = async (name, email, password) => {
    const userCredential = await createUserWithEmailAndPassword(auth, email, password);
    if (name) {
      try {
        await updateProfile(userCredential.user, { displayName: name });
      } catch (e) {
        console.warn("Could not set displayName on Firebase user:", e);
      }
    }
    const idToken = await userCredential.user.getIdToken();
    const data = await authApi.firebaseLogin(idToken);
    localStorage.setItem('scholardesk_token', data.access_token);
    localStorage.setItem('scholardesk_user', JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const loginWithGoogle = async () => {
    const userCredential = await signInWithPopup(auth, googleProvider);
    const idToken = await userCredential.user.getIdToken();
    const data = await authApi.firebaseLogin(idToken);
    localStorage.setItem('scholardesk_token', data.access_token);
    localStorage.setItem('scholardesk_user', JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
    return data.user;
  };

  const logout = async () => {
    try {
      await signOut(auth);
    } catch (e) {
      console.warn("Firebase signout error:", e);
    }
    localStorage.removeItem('scholardesk_token');
    localStorage.removeItem('scholardesk_user');
    setToken(null);
    setUser(null);
  };

  const isAdmin = user?.role === 'admin';

  return (
    <AuthContext.Provider value={{ user, token, role: user?.role, isAdmin, login, register, loginWithGoogle, logout, loading }}>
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
