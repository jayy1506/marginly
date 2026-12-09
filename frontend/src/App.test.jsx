import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import React from 'react';
import { MemoryRouter } from 'react-router-dom';
import { resolveApiUrl } from './api/client';
import { StatusTracker } from './components/StatusTracker';
import { ErrorBoundary } from './components/ErrorBoundary';
import { AcademicTools } from './pages/AcademicTools';

describe('Marginly Frontend Verification', () => {
  it('resolveApiUrl handles relative /api/ paths and avoids double prefixes', () => {
    expect(resolveApiUrl('/api/v1/files/download/1?token=abc')).toContain('/api/v1/files/download/1?token=abc');
    expect(resolveApiUrl('/payment-qr.jpg')).toBe('/payment-qr.jpg');
    expect(resolveApiUrl('https://example.com/a')).toBe('https://example.com/a');
  });

  it('StatusTracker renders all workflow steps and rejected state cleanly', () => {
    const { rerender } = render(<StatusTracker status="ready" />);
    expect(screen.getByText('Preview Ready')).toBeTruthy();
    rerender(<StatusTracker status="rejected" />);
    expect(screen.getByText('Submission Not Accepted')).toBeTruthy();
  });

  it('ErrorBoundary catches child rendering errors gracefully', () => {
    const Boom = () => {
      throw new Error('Test render error');
    };
    render(
      <ErrorBoundary>
        <Boom />
      </ErrorBoundary>
    );
    expect(screen.getByText('Something went wrong')).toBeTruthy();
  });

  it('AcademicTools renders accessible form labels and submit button', () => {
    render(
      <MemoryRouter>
        <AcademicTools />
      </MemoryRouter>
    );
    expect(screen.getByText('Academic Manuscript Readiness Analyzer')).toBeTruthy();
    expect(screen.getByRole('button', { name: /Generate Pre-Submission Readiness Report/i })).toBeTruthy();
  });
});
