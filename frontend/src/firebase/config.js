import { initializeApp } from "firebase/app";
import { getAnalytics, isSupported } from "firebase/analytics";
import { 
  getAuth, 
  GoogleAuthProvider, 
  signInWithPopup, 
  signInWithEmailAndPassword, 
  createUserWithEmailAndPassword, 
  signOut,
  sendPasswordResetEmail,
  sendEmailVerification,
  updateProfile
} from "firebase/auth";

export const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY || "AIzaSyDRF_Y1UIal6m5rNuQs68XCzkNGkZr9fGU",
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN || "scholardesk-ab418.firebaseapp.com",
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID || "scholardesk-ab418",
  storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET || "scholardesk-ab418.firebasestorage.app",
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID || "54053819825",
  appId: import.meta.env.VITE_FIREBASE_APP_ID || "1:54053819825:web:44fa5972fe282066555990",
  measurementId: import.meta.env.VITE_FIREBASE_MEASUREMENT_ID || "G-FKVLK0XQK4"
};

// Initialize Firebase App
const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export const googleProvider = new GoogleAuthProvider();

// Optional Analytics initialization
let analyticsInstance = null;
export const getFirebaseAnalytics = async () => {
  if (typeof window !== "undefined" && !analyticsInstance && await isSupported()) {
    try {
      analyticsInstance = getAnalytics(app);
    } catch (e) {
      console.warn("Firebase Analytics initialization skipped:", e);
    }
  }
  return analyticsInstance;
};

export {
  signInWithPopup,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  signOut,
  sendPasswordResetEmail,
  sendEmailVerification,
  updateProfile
};

export default app;
