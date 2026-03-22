"use client";

import { create } from "zustand";

type BillUiStore = {
  lastUploadMessage: string | null;
  setLastUploadMessage: (message: string | null) => void;
};

export const useBillUiStore = create<BillUiStore>((set) => ({
  lastUploadMessage: null,
  setLastUploadMessage: (message) => set({ lastUploadMessage: message })
}));
