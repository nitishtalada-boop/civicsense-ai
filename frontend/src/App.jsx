import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { ToastProvider } from './hooks/useToast';
import PublicLayout from './layouts/PublicLayout';
import AdminLayout from './layouts/AdminLayout';
import LandingPage from './pages/LandingPage';
import CitizenPortalPage from './pages/CitizenPortalPage';
import DashboardPage from './pages/admin/DashboardPage';
import SemanticAnalysisPage from './pages/admin/SemanticAnalysisPage';
import ClusterExplorerPage from './pages/admin/ClusterExplorerPage';
import PriorityIntelligencePage from './pages/admin/PriorityIntelligencePage';
import GeographicIntelligencePage from './pages/admin/GeographicIntelligencePage';
import ModelEvaluationPage from './pages/admin/ModelEvaluationPage';
import DatasetManagementPage from './pages/admin/DatasetManagementPage';
import SettingsPage from './pages/admin/SettingsPage';

export default function App() {
  return (
    <ToastProvider>
      <BrowserRouter>
        <Routes>
          {/* Public & Citizen Experience */}
          <Route element={<PublicLayout />}>
            <Route path="/" element={<LandingPage />} />
            <Route path="/report" element={<CitizenPortalPage />} />
          </Route>

          {/* Administrative Intelligence Console */}
          <Route path="/admin" element={<AdminLayout />}>
            <Route index element={<DashboardPage />} />
            <Route path="semantic" element={<SemanticAnalysisPage />} />
            <Route path="clusters" element={<ClusterExplorerPage />} />
            <Route path="priority" element={<PriorityIntelligencePage />} />
            <Route path="geo" element={<GeographicIntelligencePage />} />
            <Route path="evaluation" element={<ModelEvaluationPage />} />
            <Route path="datasets" element={<DatasetManagementPage />} />
            <Route path="settings" element={<SettingsPage />} />
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </ToastProvider>
  );
}
