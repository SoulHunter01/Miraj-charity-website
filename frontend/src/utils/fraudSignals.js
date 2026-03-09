/**
 * Step 5 — Fraud signals for donation flow: device_id, time on site, page views.
 * Use in donate pages and send with POST /api/auth/fundraisers/:id/donate/
 */

const DEVICE_ID_KEY = "fraud_device_id";
const DONATE_SESSION_START_KEY = "fraud_donate_session_start";
const DONATE_PAGE_VIEWS_KEY = "fraud_donate_page_views";

function uuid() {
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0;
    const v = c === "x" ? r : (r & 0x3) | 0x8;
    return v.toString(16);
  });
}

/** Stable device/browser ID (localStorage). */
export function getDeviceId() {
  try {
    let id = localStorage.getItem(DEVICE_ID_KEY);
    if (!id) {
      id = uuid();
      localStorage.setItem(DEVICE_ID_KEY, id);
    }
    return id;
  } catch {
    return uuid();
  }
}

/** Call when user enters donate flow (e.g. public page or checkout). */
export function setDonateSessionStart() {
  try {
    const t = Date.now();
    sessionStorage.setItem(DONATE_SESSION_START_KEY, String(t));
    let n = parseInt(sessionStorage.getItem(DONATE_PAGE_VIEWS_KEY) || "0", 10);
    sessionStorage.setItem(DONATE_PAGE_VIEWS_KEY, String(n + 1));
  } catch (_) {}
}

/** Call on each donate-flow page (checkout, confirm) to increment page views. */
export function incrementDonatePageViews() {
  try {
    let n = parseInt(sessionStorage.getItem(DONATE_PAGE_VIEWS_KEY) || "0", 10);
    sessionStorage.setItem(DONATE_PAGE_VIEWS_KEY, String(n + 1));
  } catch (_) {}
}

/** Seconds since session start (for time_on_site_seconds_before_donate). */
export function getTimeOnSiteSecondsBeforeDonate() {
  try {
    const start = sessionStorage.getItem(DONATE_SESSION_START_KEY);
    if (!start) return null;
    const sec = Math.floor((Date.now() - parseInt(start, 10)) / 1000);
    return Math.max(0, sec);
  } catch {
    return null;
  }
}

/** Page views count in this donate session. */
export function getPageViewsBeforeDonate() {
  try {
    const n = parseInt(sessionStorage.getItem(DONATE_PAGE_VIEWS_KEY) || "0", 10);
    return Math.max(0, n);
  } catch {
    return 0;
  }
}

/** Payload to merge into donate POST body. */
export function getFraudSignalsPayload() {
  return {
    device_id: getDeviceId(),
    time_on_site_seconds_before_donate: getTimeOnSiteSecondsBeforeDonate(),
    num_page_views_before_donate: getPageViewsBeforeDonate(),
  };
}
