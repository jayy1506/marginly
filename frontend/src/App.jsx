import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { ErrorBoundary } from './components/ErrorBoundary';
import { Navbar } from './components/Navbar';
import { ProtectedRoute } from './components/ProtectedRoute';
import { Home } from './pages/Home';
import { AcademicTools } from './pages/AcademicTools';
import { ServicesCatalog } from './pages/ServicesCatalog';
import { Onboarding } from './pages/Onboarding';
import { Resources } from './pages/Resources';
import { Institutional } from './pages/Institutional';
import { Login } from './pages/Login';
import { Register } from './pages/Register';
import { ForgotPassword } from './pages/ForgotPassword';
import { UserDashboard } from './pages/UserDashboard';
import { NewRequest } from './pages/NewRequest';
import { RequestDetail } from './pages/RequestDetail';
import { AdminDashboard } from './pages/AdminDashboard';
import { Terms } from './pages/Terms';
import { Privacy } from './pages/Privacy';
import { Refund } from './pages/Refund';
import { AcademicIntegrity } from './pages/AcademicIntegrity';
import { Contact } from './pages/Contact';

export function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
      <Router>
        <div className="min-h-screen flex flex-col bg-slate-50 font-sans text-slate-900 antialiased">
          <Navbar />
          <main className="flex-1">
            <Routes>
              {/* Public Marketing & Information Routes */}
              <Route path="/" element={<Home />} />
              <Route path="/tools" element={<AcademicTools />} />
              <Route path="/services" element={<ServicesCatalog />} />
              <Route path="/services/:slug" element={<ServicesCatalog />} />
              <Route path="/onboarding" element={<Onboarding />} />
              <Route path="/resources" element={<Resources />} />
              <Route path="/resources/:slug" element={<Resources />} />
              <Route path="/institutional" element={<Institutional />} />
              <Route path="/login" element={<Login />} />
              <Route path="/register" element={<Register />} />
              <Route path="/forgot-password" element={<ForgotPassword />} />
              <Route path="/terms" element={<Terms />} />
              <Route path="/privacy" element={<Privacy />} />
              <Route path="/refund" element={<Refund />} />
              <Route path="/academic-integrity" element={<AcademicIntegrity />} />
              <Route path="/contact" element={<Contact />} />

              {/* Author / Researcher Protected Routes */}
              <Route
                path="/dashboard"
                element={
                  <ProtectedRoute>
                    <UserDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/new-request"
                element={
                  <ProtectedRoute>
                    <NewRequest />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/requests/:id"
                element={
                  <ProtectedRoute>
                    <RequestDetail />
                  </ProtectedRoute>
                }
              />

              {/* Admin Protected Operations Center */}
              <Route
                path="/admin"
                element={
                  <ProtectedRoute requiredRole="admin">
                    <AdminDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/*"
                element={
                  <ProtectedRoute requiredRole="admin">
                    <AdminDashboard />
                  </ProtectedRoute>
                }
              />

              {/* Catch-all redirect */}
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </main>
        </div>
      </Router>
      </AuthProvider>
    </ErrorBoundary>
  );
}

export default App;
