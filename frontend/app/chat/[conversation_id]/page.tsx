import { notFound } from "next/navigation";
import { auth } from "@/src/auth/auth";
import {
  getUserConversations,
  getConversationMessages,
} from "@/src/lib/api/chat";
import ChatConversationClientView from "@/components/chat/ChatConversationClientView";

interface PageProps {
  params: Promise<{
    conversation_id: string;
  }>;
}

export default async function ChatConversationPage({ params }: PageProps) {
  const { conversation_id } = await params;

  if (!conversation_id) {
    notFound();
  }

  const session = await auth();
  const token = session?.backendAccessToken;

  // 1. Check conversation availability for user
  const userConversations = await getUserConversations(token);
  const matchedConversation = userConversations.find(
    (conv) => conv._id === conversation_id
  );

  // 2. If conversation does not exist or user doesn't own it, trigger 404 error page
  if (!matchedConversation) {
    notFound();
  }

  // 3. Fetch conversation messages
  const messages = await getConversationMessages(conversation_id, token);

  return (
    <ChatConversationClientView
      conversationId={conversation_id}
      initialMessages={messages}
      initialConversation={matchedConversation}
    />
  );
}
