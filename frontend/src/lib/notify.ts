// lib/notificationManager.ts

import type { AppStore } from "@/src/lib/store";
import {
  addNotification,
  NotificationTime,
  removeNotification,
  type NotificationType,
} from "@/src/lib/slices/notificationSlice";

let store: AppStore | null = null;

export const registerNotificationStore = (appStore: AppStore) => {
  store = appStore;
};

export const notify = (
  type: NotificationType,
  title: string,
  message: string,
) => {
  if (!store) {
    console.warn("Notification store has not been initialized.");
    return;
  }

  const id = crypto.randomUUID();

  store.dispatch(
    addNotification({
      id,
      type,
      title,
      message,
    }),
  );
};
