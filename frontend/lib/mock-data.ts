import type { BillDetail, BillSummary, ChatResponse } from "@/lib/types";

export const mockBills: BillDetail[] = [
  {
    id: "demo-bill-1",
    source_file_name: "dmart-weekly-run.pdf",
    store_name: "Dmart",
    bill_date: "2026-03-18",
    uploaded_at: "2026-03-18T11:00:00.000Z",
    processed_at: "2026-03-18T11:02:00.000Z",
    status: "done",
    total_amount: 892,
    currency: "INR",
    image_url: null,
    raw_text: "Receipt: Dmart\nMilk\nTomato\nSalt\nTotal 892.00",
    items: [
      {
        id: "item-1",
        name: "Milk",
        quantity: 2,
        unit_price: 54,
        total_price: 108,
        category: "Dairy",
        confidence_score: 0.92
      },
      {
        id: "item-2",
        name: "Tomato",
        quantity: 1,
        unit_price: 48,
        total_price: 48,
        category: "Vegetables",
        confidence_score: 0.88
      },
      {
        id: "item-3",
        name: "Salt",
        quantity: 1,
        unit_price: 22,
        total_price: 22,
        category: "Staples",
        confidence_score: 0.95
      }
    ]
  },
  {
    id: "demo-bill-2",
    source_file_name: "freshmart-fruits.jpg",
    store_name: "Freshmart",
    bill_date: "2026-03-14",
    uploaded_at: "2026-03-14T15:30:00.000Z",
    processed_at: "2026-03-14T15:31:00.000Z",
    status: "done",
    total_amount: 436,
    currency: "INR",
    image_url: null,
    raw_text: "Receipt: Freshmart\nApple\nBanana\nBread\nTotal 436.00",
    items: [
      {
        id: "item-4",
        name: "Apple",
        quantity: 1,
        unit_price: 140,
        total_price: 140,
        category: "Fruits",
        confidence_score: 0.93
      },
      {
        id: "item-5",
        name: "Banana",
        quantity: 1,
        unit_price: 86,
        total_price: 86,
        category: "Fruits",
        confidence_score: 0.91
      },
      {
        id: "item-6",
        name: "Bread",
        quantity: 2,
        unit_price: 105,
        total_price: 210,
        category: "Bakery",
        confidence_score: 0.9
      }
    ]
  }
];

export function listMockBillSummaries(): BillSummary[] {
  return mockBills.map(({ items, raw_text, image_url, processed_at, ...summary }) => summary);
}

export function getMockBill(id: string): BillDetail | null {
  return mockBills.find((bill) => bill.id === id) ?? null;
}

export function getMockChatResponse(message: string): ChatResponse {
  const lowered = message.toLowerCase();
  if (lowered.includes("total") || lowered.includes("spent")) {
    return {
      answer: "Mock summary: across the sample bills, the visible total is INR 1328.00."
    };
  }

  return {
    answer: "Mock response: ask about total spend or recent bills once the backend is running."
  };
}
