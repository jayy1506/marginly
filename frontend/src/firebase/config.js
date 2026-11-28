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
  updateProfile
} from "firebase/auth";

export const firebaseConfig = {
  apiKey: "AIzaSyDRF_Y1UIal6m5rNuQs68XCzkNGkZr9fGU",
  authDomain: "scholardesk-ab418.firebaseapp.com",
  projectId: "scholardesk-ab418",
  storageBucket: "scholardesk-ab418.firebasestorage.app",
  messagingSenderId: "54053819825",
  appId: "1:54053819825:web:44fa5972fe282066555990",
  measurementId: "G-FKVLK0XQK4"
};

// Initialize Firebase App
const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export const googleProvider = new GoogleAuthProvider();

// Optional Analytics initialization
let analyticsInstance = null;
export const getFirebaseAnalytics = async () => {
  if (typeof window !== "undefined" && !analyticsInstance && await isSupported()) {
    analyticsInstance = getAnalytics(app);
  }
  return analyticsInstance;
};

export {
  signInWithPopup,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  signOut,
  sendPasswordResetEmail,
  updateProfile
};

export default app;
