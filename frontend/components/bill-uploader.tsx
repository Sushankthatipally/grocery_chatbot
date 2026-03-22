"use client";

import { useRef, useState, useTransition } from "react";
import { useRouter } from "next/navigation";

import { uploadBill } from "@/lib/api";
import { useBillUiStore } from "@/store/bills-store";

export function BillUploader() {
  const inputRef = useRef<HTMLInputElement>(null);
  const router = useRouter();
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();
  const lastUploadMessage = useBillUiStore((state) => state.lastUploadMessage);
  const setLastUploadMessage = useBillUiStore((state) => state.setLastUploadMessage);

  function resetSelection() {
    setSelectedFile(null);
    if (inputRef.current) {
      inputRef.current.value = "";
    }
  }

  function handleFileChange(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0] ?? null;
    setSelectedFile(file);
    setError(null);
  }

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedFile) {
      setError("Choose a PDF or image file before uploading.");
      return;
    }

    startTransition(async () => {
      try {
        const response = await uploadBill(selectedFile);
        setLastUploadMessage(response.message);
        setError(null);
        resetSelection();
        router.refresh();
      } catch (uploadError) {
        const message =
          uploadError instanceof Error
            ? uploadError.message
            : "The upload failed. Check that the backend is running and try again.";
        setError(message);
      }
    });
  }

  return (
    <section className="panel">
      <div className="grid gap-6 lg:grid-cols-[1fr_0.85fr]">
        <div>
          <p className="eyebrow">Upload</p>
          <h2 className="mt-3 font-display text-3xl text-ink">Start a new bill intake.</h2>
          <p className="mt-4 max-w-xl text-sm leading-7 text-ink/75">
            This upload flow runs OCR support when helpful, sends the receipt to Gemini for strict
            JSON extraction, and stores that same JSON output in MongoDB for bill history and chat.
          </p>

          <form className="mt-6 space-y-4" onSubmit={handleSubmit}>
            <label className="block rounded-[24px] border border-dashed border-ink/20 bg-shell p-5">
              <span className="block text-sm font-semibold text-ink">Choose bill file</span>
              <span className="mt-2 block text-sm text-ink/65">
                Supported: PDF, PNG, JPG, JPEG, WEBP
              </span>
              <input
                ref={inputRef}
                type="file"
                accept=".pdf,image/png,image/jpeg,image/webp"
                className="mt-4 block w-full text-sm text-ink/80"
                onChange={handleFileChange}
              />
            </label>

            <div className="flex flex-wrap items-center gap-3">
              <button
                type="submit"
                className="cta-primary disabled:cursor-not-allowed disabled:opacity-60"
                disabled={isPending}
              >
                {isPending ? "Uploading..." : "Upload Bill"}
              </button>
              <button type="button" className="cta-secondary" onClick={resetSelection}>
                Clear
              </button>
            </div>
          </form>
        </div>

        <div className="panel-muted">
          <p className="text-sm font-semibold uppercase tracking-[0.22em] text-moss">
            Upload status
          </p>
          <div className="mt-4 space-y-4 text-sm leading-7 text-ink/75">
            <p>{selectedFile ? `Ready: ${selectedFile.name}` : "No file selected yet."}</p>
            <p>{lastUploadMessage || "Your last successful upload message will appear here."}</p>
            {error ? <p className="font-semibold text-ember">{error}</p> : null}
          </div>
        </div>
      </div>
    </section>
  );
}
