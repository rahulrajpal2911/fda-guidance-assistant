import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  test: {
    globals: true,
    environment: "jsdom",
    setupFiles: ["./src/test-setup.ts"],
    coverage: {
      provider: "v8",
      reporter: ["text", "lcov"],
      // main.tsx and amplify-config.ts only wire the app together at start-up
      include: ["src/**/*.{ts,tsx}"],
      exclude: ["src/main.tsx", "src/amplify-config.ts", "src/test-setup.ts", "src/__tests__/**"],
      thresholds: {
        lines: 80,
        functions: 80,
        branches: 80,
        statements: 80,
      },
    },
  },
  build: {
    outDir: "dist",
    sourcemap: false,
  },
});
