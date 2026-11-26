import { useEffect, useRef, useState } from 'react';
import { activeOn, localDate, storage, type Reminder } from './storage';

const pad = (n: number) => String(n).padStart(2, '0');

/** Is this reminder due at this minute? (within its dates, not paused; weekly ones only on the start weekday) */
export function isDue(r: Reminder, now: Date): boolean {
  return activeOn(r, now) && r.times.includes(`${pad(now.getHours())}:${pad(now.getMinutes())}`);
}

/**
 * Checks the saved reminders while the app is open and, at a reminder time, shows a browser notification (if the user
 * allowed it) and returns an in-app message. Each reminder time notifies once per day. Nothing runs when the app is closed.
 */
export function useReminderNotifier(message: (name: string) => string, detail: (r: Reminder) => string = (r) => r.note): {
  due: string | null; dismiss: () => void;
} {
  const [due, setDue] = useState<string | null>(null);
  const sent = useRef(new Set<string>());
  const msgRef = useRef(message);
  const detailRef = useRef(detail);
  useEffect(() => { msgRef.current = message; detailRef.current = detail; });

  useEffect(() => {
    const check = async () => {
      const now = new Date();
      for (const r of await storage.reminders.list()) {
        const key = `${r.id}|${localDate(now)}|${pad(now.getHours())}:${pad(now.getMinutes())}`;
        if (!isDue(r, now) || sent.current.has(key)) continue;
        sent.current.add(key);
        const text = msgRef.current(r.medicine);
        const more = detailRef.current(r);
        setDue(more ? `${text} — ${more}` : text);
        try {
          if ('Notification' in window && Notification.permission === 'granted') {
            new Notification(text, { body: more || undefined, tag: key });
          }
        } catch { /* some browsers only allow notifications from a service worker */ }
      }
    };
    void check();
    const id = setInterval(() => { void check(); }, 20000);
    return () => clearInterval(id);
  }, []);

  return { due, dismiss: () => setDue(null) };
}
