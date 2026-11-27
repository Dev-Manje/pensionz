// Product branding in one place. Pension+ (decided 2026-11-27) is a product of Start; to re-theme it
// (logo, name, colours), change this file, the files in src/assets/brand and public/ (favicons), and the
// matching BRAND_* settings in backend/app/core/config.py — nothing else. Master logo files: docs/brand/.
import logo from "./assets/brand/pensionplus-logo.svg";
import symbol from "./assets/brand/pensionplus-symbol.svg";
import vendorLogo from "./assets/brand/start-logo.png";

export const BRAND = {
  name: "Pension+",
  // The company behind the product, shown small on the sign-in pages.
  vendor: "Start",
  // Who runs the funds, as members and principal officers should read it.
  administrator: "your pension administrator",
  logo,
  symbol,
  vendorLogo,
  colors: {
    // Indigo of the logo; the leaves' green and the plus's gold are accents in the logo only.
    primary: "#262a6e",
    primaryDark: "#1a1d52",
    primaryLight: "#4b5096",
    background: "#f4f5f8",
    authGradientTop: "#e5e8f4",
  },
} as const;
