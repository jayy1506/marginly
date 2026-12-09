import { initializeApp, getApps } from 'firebase/app';
import { getAuth, GoogleAuthProvider, signInWithPopup } from 'firebase/auth';

const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY || 'AIzaSyDRF_Y1UIal6m5rNuQs68XCzkNGkZr9fGU',
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN || 'scholardesk-ab418.firebaseapp.com',
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID || 'scholardesk-ab418',
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID || '54053819825',
  appId: import.meta.env.VITE_FIREBASE_APP_ID || '1:54053819825:web:44fa5972fe282066555990',
};

const app = getApps().length ? getApps()[0] : initializeApp(firebaseConfig);
const auth = getAuth(app);
const googleProvider = new GoogleAuthProvider();
googleProvider.setCustomParameters({ prompt: 'select_account' });

export async function signInWithGooglePopup() {
  const result = await signInWithPopup(auth, googleProvider);
  const credential = GoogleAuthProvider.credentialFromResult(result);
  const idToken = credential?.idToken;
  if (!idToken) {
    throw new Error('Google sign-in did not return a valid ID token.');
  }
  return idToken;
}

export function getGoogleAuthErrorMessage(err) {
  if (err?.code === 'auth/popup-closed-by-user' || err?.code === 'auth/cancelled-popup-request') {
    return 'Google sign-in was cancelled.';
  }
  if (err?.code === 'auth/popup-blocked') {
    return 'Pop-up was blocked by your browser. Please allow pop-ups and try again.';
  }
  return err?.response?.data?.detail || err?.message || 'Google sign-in failed. Please try again.';
}
