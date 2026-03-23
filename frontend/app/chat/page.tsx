import { ChatWindow } from "@/components/chat-window";

type ChatPageProps = {
  searchParams?: Promise<{ prompt?: string }>;
};

export default async function ChatPage({ searchParams }: ChatPageProps) {
  const resolvedSearchParams = searchParams ? await searchParams : undefined;
  const initialPrompt = resolvedSearchParams?.prompt ?? "";

  return (
    <div className="space-y-8">
      <section className="hero-card">
        <p className="eyebrow">Chat</p>
        <h1 className="section-title mt-3">Ask your grocery history a plain-language question.</h1>
        <p className="mt-4 max-w-2xl text-base leading-7 text-ink/75">
          Each answer is grounded in the receipt JSON already stored in MongoDB, so the assistant
          responds from your saved bill history instead of a mock conversation path.
        </p>
      </section>

      <ChatWindow initialDraft={initialPrompt} />
    </div>
  );
}
