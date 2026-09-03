// components/notifications/NotificationToast.tsx

"use client";

import { X } from "lucide-react";

import type { Notification } from "@/src/lib/slices/notificationSlice";

interface NotificationToastProps {
  notification: Notification;
  onClose: () => void;
}

export function NotificationToast({
  notification,
  onClose,
}: NotificationToastProps) {
  return (
    <div className="w-95 rounded-lg border bg-background p-4 shadow-lg">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h4 className="font-semibold">{notification.title}</h4>

          <p className="mt-1 text-sm text-muted-foreground">
            {notification.message}
          </p>
        </div>

        <button
          onClick={onClose}
          className="text-muted-foreground hover:text-foreground"
        >
          <X className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}
