import React, { Suspense, lazy } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { ErrorBoundary } from './components/ErrorBoundary';
import { Navbar } from './components/Navbar';
import { ProtectedRoute } from './components/ProtectedRoute';
import { Home } from './pages/Home';
import { Login } from './pages/Login';
import { Register } from './pages/Register';
import { ForgotPassword } from './pages/ForgotPassword';

const AcademicTools = lazy(() => import('./pages/AcademicTools').then((m) => ({ default: m.AcademicTools })));
const ServicesCatalog = lazy(() => import('./pages/ServicesCatalog').then((m) => ({ default: m.ServicesCatalog })));
const Onboarding = lazy(() => import('./pages/Onboarding').then((m) => ({ default: m.Onboarding })));
const Resources = lazy(() => import('./pages/Resources').then((m) => ({ default: m.Resources })));
const Institutional = lazy(() => import('./pages/Institutional').then((m) => ({ default: m.Institutional })));
const UserDashboard = lazy(() => import('./pages/UserDashboard').then((m) => ({ default: m.UserDashboard })));
const NewRequest = lazy(() => import('./pages/NewRequest').then((m) => ({ default: m.NewRequest })));
const RequestDetail = lazy(() => import('./pages/RequestDetail').then((m) => ({ default: m.RequestDetail })));
const AdminDashboard = lazy(() => import('./pages/AdminDashboard').then((m) => ({ default: m.AdminDashboard })));
const AdminCustomerProfile = lazy(() => import('./pages/AdminCustomerProfile').then((m) => ({ default: m.AdminCustomerProfile })));
const AdminManuscriptWorkspace = lazy(() => import('./pages/AdminManuscriptWorkspace').then((m) => ({ default: m.AdminManuscriptWorkspace })));
const Terms = lazy(() => import('./pages/Terms').then((m) => ({ default: m.Terms })));
const Privacy = lazy(() => import('./pages/Privacy').then((m) => ({ default: m.Privacy })));
const Refund = lazy(() => import('./pages/Refund').then((m) => ({ default: m.Refund })));
const AcademicIntegrity = lazy(() => import('./pages/AcademicIntegrity').then((m) => ({ default: m.AcademicIntegrity })));
const Contact = lazy(() => import('./pages/Contact').then((m) => ({ default: m.Contact })));
const HelpCenter = lazy(() => import('./pages/HelpCenter').then((m) => ({ default: m.HelpCenter })));
const Documentation = lazy(() => import('./pages/Documentation').then((m) => ({ default: m.Documentation })));

const RouteFallback = () => (
  <div className="min-h-[40vh] flex items-center justify-center px-4">
    <div className="flex items-center space-x-2.5 text-sm text-slate-500">
      <div className="w-4 h-4 border-2 border-brand-600 border-t-transparent rounded-full animate-spin" />
      <span>Loading page...</span>
    </div>
  </div>
);

export function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
      <Router>
        <div className="min-h-screen flex flex-col bg-slate-50 font-sans text-slate-900 antialiased">
          <Navbar />
          <main className="flex-1">
            <Suspense fallback={<RouteFallback />}>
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
              <Route path="/help" element={<HelpCenter />} />
              <Route path="/documentation" element={<Documentation />} />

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
                path="/admin/customers/:customerId"
                element={
                  <ProtectedRoute requiredRole="admin">
                    <AdminCustomerProfile />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/admin/customers/:customerId/requests/:requestId"
                element={
                  <ProtectedRoute requiredRole="admin">
                    <AdminManuscriptWorkspace />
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
            </Suspense>
          </main>
        </div>
      </Router>
      </AuthProvider>
    </ErrorBoundary>
  );
}

export default App;
