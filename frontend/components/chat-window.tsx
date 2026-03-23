"use client";

import { useState, useTransition } from "react";

import { askChat } from "@/lib/api";

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

const starterMessages: ChatMessage[] = [
  {
    role: "assistant",
    content:
      "Ask about recent bills, total spend, or parsed items. I will answer from the receipt JSON already stored in MongoDB."
  }
];

type ChatWindowProps = {
  initialDraft?: string;
};

export function ChatWindow({ initialDraft = "" }: ChatWindowProps) {
  const [messages, setMessages] = useState<ChatMessage[]>(starterMessages);
  const [draft, setDraft] = useState(initialDraft);
  const [error, setError] = useState<string | null>(null);
  const [isPending, startTransition] = useTransition();

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const message = draft.trim();
    if (!message) {
      return;
    }

    setMessages((current) => [...current, { role: "user", content: message }]);
    setDraft("");
    setError(null);

    startTransition(async () => {
      try {
        const response = await askChat(message);
        setMessages((current) => [...current, { role: "assistant", content: response.answer }]);
      } catch (chatError) {
        const messageText =
          chatError instanceof Error
            ? chatError.message
            : "Chat request failed. Start the backend or check the API URL.";
        setError(messageText);
      }
    });
  }

  return (
    <section className="panel">
      <div className="grid gap-6 lg:grid-cols-[1fr_0.8fr]">
        <div className="space-y-4">
          {messages.map((message, index) => (
            <article
              key={`${message.role}-${index}`}
              className={
                message.role === "assistant"
                  ? "rounded-[24px] bg-shell p-4 text-sm leading-7 text-ink/80"
                  : "rounded-[24px] bg-ink p-4 text-sm leading-7 text-shell"
              }
            >
              <p className="mb-2 text-xs font-semibold uppercase tracking-[0.18em] opacity-70">
                {message.role}
              </p>
              <p>{message.content}</p>
            </article>
          ))}
        </div>

        <div className="panel-muted">
          <p className="text-sm font-semibold uppercase tracking-[0.22em] text-moss">Prompt</p>
          <form className="mt-4 space-y-4" onSubmit={handleSubmit}>
            <textarea
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              rows={7}
              placeholder="What did I spend in total?"
              className="w-full rounded-[20px] border border-ink/12 bg-white px-4 py-3 text-sm text-ink outline-none transition focus:border-ink/30"
            />
            <button
              type="submit"
              className="cta-primary disabled:cursor-not-allowed disabled:opacity-60"
              disabled={isPending}
            >
              {isPending ? "Thinking..." : "Send Question"}
            </button>
          </form>
          {error ? <p className="mt-4 text-sm font-semibold text-ember">{error}</p> : null}
        </div>
      </div>
    </section>
  );
}
