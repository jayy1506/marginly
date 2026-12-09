import { describe, it, expect, vi, afterEach } from 'vitest';
import { render, screen, fireEvent, cleanup } from '@testing-library/react';
import React, { useState } from 'react';
import { MultiFileUploader } from './components/MultiFileUploader';

const Wrapper = ({ onRetry }) => {
  const [items, setItems] = useState([]);
  return (
    <MultiFileUploader
      items={items}
      setItems={setItems}
      onRetryFile={onRetry}
    />
  );
};

describe('MultiFileUploader', () => {
  afterEach(() => {
    cleanup();
  });

  it('supports multiple files, adding more files, duplicate rejection, oversized rejection, and removal', () => {
    render(<Wrapper />);
    const input = document.getElementById('multi-file-upload');

    const f1 = new File(['hello pdf'], 'paper1.pdf', { type: 'application/pdf', lastModified: 100 });
    const f2 = new File(['hello docx'], 'notes.docx', {
      type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      lastModified: 200,
    });

    fireEvent.change(input, { target: { files: [f1, f2] } });
    expect(screen.getByText('paper1.pdf')).toBeTruthy();
    expect(screen.getByText('notes.docx')).toBeTruthy();
    expect(screen.getByText(/2 \/ 20 files selected/)).toBeTruthy();

    // Adding duplicate f1 shows alert and does not duplicate
    fireEvent.change(input, { target: { files: [f1] } });
    expect(screen.getByRole('alert').textContent).toContain('duplicate file');
    expect(screen.getByText(/2 \/ 20 files selected/)).toBeTruthy();

    // Oversized file (>20 MB) rejected
    const big = new File(['x'], 'huge.pdf', { type: 'application/pdf' });
    Object.defineProperty(big, 'size', { value: 21 * 1024 * 1024 });
    fireEvent.change(input, { target: { files: [big] } });
    expect(screen.getByRole('alert').textContent).toContain('20 MB');

    // Individual removal
    fireEvent.click(screen.getByLabelText('Remove paper1.pdf'));
    expect(screen.queryByText('paper1.pdf')).toBeNull();
    expect(screen.getByText(/1 \/ 20 files selected/)).toBeTruthy();

    // Remove All
    fireEvent.click(screen.getByText('Remove All'));
    expect(screen.queryByText('notes.docx')).toBeNull();
  });

  it('renders Retry button for failed items', () => {
    const retryMock = vi.fn();
    const failedItem = {
      id: 'f1',
      file: new File(['abc'], 'failed.pdf', { type: 'application/pdf' }),
      category: 'main_manuscript',
      instructions: '',
      status: 'failed',
      progress: null,
      error: 'Network error',
    };
    render(<MultiFileUploader items={[failedItem]} setItems={vi.fn()} onRetryFile={retryMock} />);
    fireEvent.click(screen.getByText('Retry'));
    expect(retryMock).toHaveBeenCalledWith('f1');
  });
});
