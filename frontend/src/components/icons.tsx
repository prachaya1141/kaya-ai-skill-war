import type { ReactNode } from "react";
const I = ({ children, size = 22 }: { children: ReactNode; size?: number }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden>{children}</svg>
);
export const HomeIcon = () => <I><path d="M3 11l9-8 9 8" /><path d="M5 10v10h14V10" /></I>;
export const PlusIcon = () => <I><path d="M12 5v14M5 12h14" /></I>;
export const TruckIcon = () => <I><path d="M1 6h13v10H1zM14 9h5l3 3v4h-8" /><circle cx="6" cy="18" r="2" /><circle cx="17" cy="18" r="2" /></I>;
export const BellIcon = () => <I><path d="M18 8a6 6 0 10-12 0c0 7-3 9-3 9h18s-3-2-3-9" /><path d="M13.7 21a2 2 0 01-3.4 0" /></I>;
export const MapIcon = () => <I><path d="M9 3L3 5v16l6-2 6 2 6-2V3l-6 2z" /><path d="M9 3v16M15 5v16" /></I>;
export const ListIcon = () => <I><path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01" /></I>;
export const SettingsIcon = () => <I><circle cx="12" cy="12" r="3" /><path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M5 19l2-2M17 7l2-2" /></I>;
export const UserIcon = () => <I><circle cx="12" cy="8" r="4" /><path d="M4 21c0-4 4-6 8-6s8 2 8 6" /></I>;
export const LeafIcon = () => <I><path d="M5 19c0-9 5-14 15-15 0 10-5 15-14 15" /><path d="M5 19c2-4 5-7 9-9" /></I>;
export const CameraIcon = () => <I><path d="M4 7h3l2-3h6l2 3h3v13H4z" /><circle cx="12" cy="13" r="4" /></I>;
export const QrIcon = () => <I><path d="M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h3v3h-3zM20 14v7M14 20h3" /></I>;
export const NavIcon = () => <I><path d="M3 11l18-8-8 18-2-8z" /></I>;
export const CheckIcon = () => <I><path d="M5 12l5 5 9-10" /></I>;
export const AlertIcon = () => <I><path d="M12 3l10 18H2z" /><path d="M12 10v5M12 18h.01" /></I>;
export const CrossIcon = () => <I><path d="M6 6l12 12M18 6L6 18" /></I>;
export const InfoIcon = () => <I><circle cx="12" cy="12" r="9" /><path d="M12 11v6M12 7.5h.01" /></I>;
export const SparkIcon = () => <I><path d="M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2z" /></I>;
