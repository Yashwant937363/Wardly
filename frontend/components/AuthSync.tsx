"use client";

import { useEffect } from "react";
import { useSession } from "next-auth/react";
import { setLogin, setUser } from "@/src/lib/slices/userSlice";
import { useAppDispatch } from "@/src/lib/hooks";
import { useRouter } from "next/navigation";

export default function AuthSync() {
  const { data: session, status } = useSession();
  const dispatch = useAppDispatch();
  const router = useRouter();

  useEffect(() => {
    if (status === "authenticated" && session?.backendUser) {
      dispatch(setUser(session.backendUser));
      dispatch(setLogin(true));
      router.replace("/home");
    }

    if (status === "unauthenticated") {
      dispatch(setLogin(false));
    }
  }, [session, status, dispatch]);

  return null;
}
