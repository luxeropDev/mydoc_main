import { create } from 'zustand';
import type { Branch } from '../types/api';
import { useBookingStore } from './useBookingStore';

interface BranchState {
  selectedBranch: Branch | null;
  setSelectedBranch: (branch: Branch) => void;
  clearBranch: () => void;
}

export const useBranchStore = create<BranchState>((set, get) => ({
  selectedBranch: null,
  setSelectedBranch: (branch) => {
    const current = get().selectedBranch;
    // Reset booking selections whenever branch changes to prevent cross-branch data mixing
    if (!current || current.id !== branch.id) {
      useBookingStore.getState().reset();
    }
    set({ selectedBranch: branch });
  },
  clearBranch: () => {
    useBookingStore.getState().reset();
    set({ selectedBranch: null });
  },
}));
