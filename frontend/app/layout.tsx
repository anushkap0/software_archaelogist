import "./globals.css";
import "@xyflow/react/dist/style.css";
import Providers from "./providers";

export const metadata = { title: "Software Archaeologist" };
export default function Root({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <head><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&display=swap" /></head>
      <body><Providers>{children}</Providers></body>
    </html>
  );
}
