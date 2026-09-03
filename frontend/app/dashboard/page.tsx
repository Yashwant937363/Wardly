// app/dashboard/page.tsx

import { auth } from "@/src/auth/auth";

export default async function Dashboard() {
  const session = await auth();

  return <pre>{JSON.stringify(session, null, 2)} </pre>;
}
