import { auth } from "@/src/auth/auth";
import { getWardrobeItems, getPendingWardrobeItems } from "@/src/lib/api/item";
import WardrobeClientView from "@/components/wardrobe/WardrobeClientView";

export const revalidate = 0; // Disable static caching so it is always SSR

export default async function WardrobePage() {
  const session = await auth();
  const token = session?.backendAccessToken;

  const [wardrobeItems, pendingItems] = await Promise.all([
    getWardrobeItems(token),
    getPendingWardrobeItems(token),
  ]);

  return (
    <WardrobeClientView
      initialItems={wardrobeItems}
      initialPendingItems={pendingItems}
      user={session?.user}
    />
  );
}
