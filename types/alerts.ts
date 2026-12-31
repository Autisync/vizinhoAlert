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
}

// Vehicle from backend API
export interface Vehicle {
  id: string;
  qr_code_token: string;
  nickname: string | null;
  driver_note?: string | null;
  is_active: boolean;
  created_at: string;
  // Auto-detected country from plate format
  country_code?: string | null;
  country_name?: string | null;
}

// QR code response from backend
export interface VehicleQR {
  qr_code_url: string;
  qr_code_data: string;
  vehicle_id: string;
}

export const ALERT_EXPIRY_DAYS = 30;
