import React from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import { ToastProvider } from './context/ToastContext'
import ProtectedRoute from './components/ProtectedRoute'

import LandingPage from './pages/LandingPage'
import CitizenRegisterPage from './pages/CitizenRegisterPage'
import CitizenLoginPage from './pages/CitizenLoginPage'
import MunicipalLoginPage from './pages/MunicipalLoginPage'
import CitizenDashboardPage from './pages/CitizenDashboardPage'
import AIDetectionPage from './pages/AIDetectionPage'
import SubmitReportPage from './pages/SubmitReportPage'
import MyReportsPage from './pages/MyReportsPage'
import ReportDetailsPage from './pages/ReportDetailsPage'
import RoadDamageMapPage from './pages/RoadDamageMapPage'
import MunicipalDashboardPage from './pages/MunicipalDashboardPage'
import MunicipalReportsPage from './pages/MunicipalReportsPage'
import AnalyticsDashboardPage from './pages/AnalyticsDashboardPage'
import ChatbotPage from './pages/ChatbotPage'
import ProfilePage from './pages/ProfilePage'

export default function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            {/* Public Routes */}
            <Route path="/" element={<LandingPage />} />
            <Route path="/register" element={<CitizenRegisterPage />} />
            <Route path="/login" element={<CitizenLoginPage />} />
            <Route path="/municipal/login" element={<MunicipalLoginPage />} />
            <Route path="/map" element={<RoadDamageMapPage />} />

            {/* Citizen & Shared Authenticated Routes */}
            <Route
              path="/citizen/dashboard"
              element={
                <ProtectedRoute>
                  <CitizenDashboardPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/detect"
              element={
                <ProtectedRoute>
                  <AIDetectionPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/submit-report"
              element={
                <ProtectedRoute>
                  <SubmitReportPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/my-reports"
              element={
                <ProtectedRoute>
                  <MyReportsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/reports/:id"
              element={
                <ProtectedRoute>
                  <ReportDetailsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/analytics"
              element={
                <ProtectedRoute>
                  <AnalyticsDashboardPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/chatbot"
              element={
                <ProtectedRoute>
                  <ChatbotPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/profile"
              element={
                <ProtectedRoute>
                  <ProfilePage />
                </ProtectedRoute>
              }
            />

            {/* Municipal Authority Exclusive Routes */}
            <Route
              path="/municipal/dashboard"
              element={
                <ProtectedRoute requiredRole="municipal">
                  <MunicipalDashboardPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/municipal/reports"
              element={
                <ProtectedRoute requiredRole="municipal">
                  <MunicipalReportsPage />
                </ProtectedRoute>
              }
            />

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ToastProvider>
  )
}

