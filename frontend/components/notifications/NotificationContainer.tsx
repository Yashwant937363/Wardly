"use client";

import { useEffect } from "react";
import { useDispatch, useSelector } from "react-redux";

import type { RootState, AppDispatch } from "@/src/lib/store";
import { removeNotification } from "@/src/lib/slices/notificationSlice";

import { NotificationToast } from "./NotificationToast";
import NotificationItem from "./NotificationItem";

export function NotificationContainer() {
  const dispatch = useDispatch<AppDispatch>();

  const notifications = useSelector(
    (state: RootState) => state.notification.notifications,
  );

  return (
    <div className="fixed right-4 top-4 z-9999 flex flex-col gap-3">
      {notifications.map((notification) => (
        <NotificationItem
          key={notification.id}
          notification={notification}
          onClose={() => dispatch(removeNotification(notification.id))}
        />
      ))}
    </div>
  );
}
