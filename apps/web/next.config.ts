import type { NextConfig } from "next";
const pages = process.env.NEXT_PUBLIC_RUNTIME === "browser";
const config: NextConfig = {
  output: pages ? "export" : "standalone",
  poweredByHeader: false,
  ...(pages ? { basePath: process.env.NEXT_PUBLIC_BASE_PATH ?? "", trailingSlash: true, images: { unoptimized: true } } : {}),
};
export default config;
