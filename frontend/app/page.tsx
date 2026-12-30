import { Dashboard } from "@/app/_components/dashboard";

// The chart and signal board can start even if the paper account is offline.
export default function Home() {
  const allowDemo = process.env.NODE_ENV === "development" && process.env.REGIMESHIFT_ALLOW_DEMO_DATA === "true";
  return <Dashboard allowDemo={allowDemo} />;
}
