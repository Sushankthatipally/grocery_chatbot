export type BillStatus = "pending" | "processing" | "done" | "failed";

export type BillItem = {
  id: string;
  hsn?: string | null;
  product_name?: string | null;
  qty?: number | string | null;
  rate?: number | string | null;
  total_value?: number | string | null;
  name: string;
  quantity: number | string | null;
  unit_price: number | string | null;
  total_price: number | string | null;
  category: string | null;
  confidence_score: number | string | null;
};

export type BillSummary = {
  id: string;
  source_file_name: string | null;
  store_name: string | null;
  bill_date: string | null;
  uploaded_at: string;
  status: BillStatus;
  total_amount: number | string | null;
  currency: string;
};

export type BillDetail = BillSummary & {
  raw_text: string | null;
  image_url: string | null;
  processed_at: string | null;
  items: BillItem[];
  gemini_payload?: Record<string, unknown> | unknown[] | null;
  analysis_provider?: string | null;
};

export type UploadBillResponse = {
  message: string;
  bill: BillDetail;
};

export type ChatResponse = {
  answer: string;
};
