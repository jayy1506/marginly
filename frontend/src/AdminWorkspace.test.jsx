import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor, cleanup } from '@testing-library/react';
import React from 'react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { AdminManuscriptWorkspace } from './pages/AdminManuscriptWorkspace';
import { adminApi } from './api/admin';

vi.mock('./api/admin', () => ({
  adminApi: {
    getWorkspace: vi.fn(),
    getWorkspaceDocuments: vi.fn(),
    getWorkspacePayments: vi.fn(),
    getWorkspaceMessages: vi.fn(),
    getWorkspaceRevisions: vi.fn(),
    getWorkspaceTimeline: vi.fn(),
    updateWorkspaceEditorial: vi.fn(),
  },
}));

describe('AdminManuscriptWorkspace', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    adminApi.getWorkspace.mockResolvedValue({
      customer: {
        id: 7,
        username: 'alice',
        name: 'Dr. Alice',
        email: 'alice@university.edu',
        email_verified: true,
        created_at: '2026-12-01T00:00:00Z',
      },
      overview: {
        id: 101,
        order_ref: 'MRG-2026-XYZ123',
        title: 'Quantum Error Correction',
        service_type: 'article',
        status: 'in_progress',
        payment_status: 'unpaid',
        payable_amount: 1000,
        deadline: '2026-12-15',
        submission_date: '2026-12-09T10:00:00Z',
        updated_at: '2026-12-09T11:00:00Z',
        progress_percent: 30,
        has_preview: false,
        has_deliverables: false,
      },
      original_submission: {
        submission_version: 1,
        schema_version: '1.0',
        submitted_at: '2026-12-09T10:00:00Z',
        original_work_confirmed: true,
      },
      service_fields: [
        { key: 'title', label: 'Title', value: 'Quantum Error Correction' },
        { key: 'abstract', label: 'Abstract', value: null },
        { key: 'research_area', label: 'Research Domain', value: 'Quantum Computing' },
      ],
      editorial: {
        internal_notes: 'Check IEEE format',
        review_observations: '',
        editorial_checklist: [],
        progress_percent: 30,
        deadline: '2026-12-15',
        status: 'in_progress',
      },
    });
    adminApi.getWorkspaceDocuments.mockResolvedValue({
      preview_url: null,
      categories: {
        original_manuscripts: [
          {
            id: 55,
            filename: 'quantum.pdf',
            mime_type: 'application/pdf',
            size_bytes: 2048,
            version_number: 1,
            validation_status: 'validated',
            uploaded_by: 'alice@university.edu',
            uploaded_at: '2026-12-09T10:05:00Z',
            download_url: '/api/v1/files/55/download?token=abc',
          },
        ],
      },
    });
  });

  afterEach(() => {
    cleanup();
  });

  it('renders workspace metadata, Not Provided for missing optional fields, and lazy-loads documents tab', async () => {
    render(
      <MemoryRouter initialEntries={['/admin/customers/7/requests/101']}>
        <Routes>
          <Route path="/admin/customers/:customerId/requests/:requestId" element={<AdminManuscriptWorkspace />} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getAllByText('Quantum Error Correction').length).toBeGreaterThan(0);
    });
    expect(screen.getByText('Not Provided')).toBeTruthy();
    expect(adminApi.getWorkspaceDocuments).not.toHaveBeenCalled();

    fireEvent.click(screen.getByText('Uploaded Documents'));
    await waitFor(() => {
      expect(adminApi.getWorkspaceDocuments).toHaveBeenCalledWith('7', '101');
      expect(screen.getByText('quantum.pdf')).toBeTruthy();
    });
  });
});
