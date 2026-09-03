"use client";
import { useRef } from "react";
import { Provider } from "react-redux";
import { makeStore, AppStore } from "../src/lib/store";
import { registerNotificationStore } from "@/src/lib/notify";
import { NotificationContainer } from "./notifications/NotificationContainer";

export default function StoreProvider({
  children,
}: {
  children: React.ReactNode;
}) {
  const storeRef = useRef<AppStore>(undefined);
  if (!storeRef.current) {
    // Create the store instance the first time this renders
    storeRef.current = makeStore();
    registerNotificationStore(storeRef.current);
  }

  return (
    <Provider store={storeRef.current}>
      {children} <NotificationContainer />
    </Provider>
  );
}
