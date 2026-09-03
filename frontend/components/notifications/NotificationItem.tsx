"use client";

import { useEffect } from "react";

import { NotificationToast } from "./NotificationToast";
import {
  Notification,
  NotificationTime,
} from "@/src/lib/slices/notificationSlice";

export default function NotificationItem({
  notification,
  onClose,
}: {
  notification: Notification;
  onClose: () => void;
}) {
  useEffect(() => {
    const timer = setTimeout(() => {
      onClose();
    }, NotificationTime[notification.type]);

    return () => clearTimeout(timer);
  }, [notification.id, notification.type, onClose]);

  return <NotificationToast notification={notification} onClose={onClose} />;
}
