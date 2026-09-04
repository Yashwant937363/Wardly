import { auth } from "@/src/auth/auth";
import { getUserConversations } from "@/src/lib/api/chat";
import ChatHistoryClientView from "@/components/chat-history/ChatHistoryClientView";

export default async function ChatHistoryPage() {
  const session = await auth();
  const token = session?.backendAccessToken;

  const conversations = await getUserConversations(token);

  return <ChatHistoryClientView initialConversations={conversations} />;
}
