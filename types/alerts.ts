// Re-export alert type constants from single source of truth
export {
  AlertType,
  ALERT_TYPES,
  ALERT_TYPE_CONFIGS,
  AlertTypeConfig,
  normalizeAlertType,
  isAlertType,
  getAlertTypeConfig,
} from "@/lib/constants/alertTypes";

// Backward compatibility alias
import { ALERT_TYPE_CONFIGS as _CONFIGS } from "@/lib/constants/alertTypes";
export const ALERT_TYPES_CONFIG = _CONFIGS;

export type AlertStatus = "active" | "acknowledged" | "resolved" | "expired" | "flagged";

/**
 * Could the owner be told? "emailed": no push could be sent, so they got an email.
 * Missing from API versions before migration 003.
 */
export type AlertDelivery = "pending" | "sent" | "emailed" | "failed";

export type AlertReportReason = "false_alert" | "harassment" | "spam";

// Alert from backend API
export interface Alert {
  id: string;
  alert_type: string;
  status: AlertStatus;
  latitude: number | null;
  longitude: number | null;
  created_at: string;
  expires_at: string;
  notification_sent_at: string | null;
  delivery?: AlertDelivery;
  /** Reported by plate: the sender won't see the owner's answer. */
  via_plate?: boolean;
  acknowledged_at: string | null;
  resolved_at: string | null;
  is_flagged: boolean;
}

// An alert this phone sent, with the owner's answer
export interface SentAlert {
  id: string;
  alert_type: string;
  status: AlertStatus;
  created_at: string;
  acknowledged_at: string | null;
  resolved_at: string | null;
  vehicle_nickname: string | null;
  delivery?: AlertDelivery;
}

// Vehicle from backend API
export interface Vehicle {
  id: string;
  qr_code_token: string;
  nickname: string | null;
  driver_note?: string | null;
  is_active: boolean;
  has_recovery_code?: boolean;
  created_at: string;
  /** Claimed with the activation code of a pre-printed sticker. */
  is_verified?: boolean;
  /** Owner only: people can report this car by typing its plate. */
  has_plate?: boolean;
  /** "member": another driver shared it with this phone. */
  role?: "owner" | "member";
  /** Owner only: how many other phones get its alerts. */
  shared_with?: number;
}

/** What a code turned out to be for. */
export interface RedeemResult {
  kind: "activated" | "recovered" | "joined";
  vehicle: Vehicle;
}

/** The backup email of this phone. */
export interface BackupEmail {
  email: string | null;
  email_pending: string | null;
  email_available: boolean;
}

// QR code response from backend
export interface VehicleQR {
  qr_code_url: string;
  qr_code_data: string;
  vehicle_id: string;
}

export const ALERT_EXPIRY_DAYS = 30;
