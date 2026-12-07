import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vite";

// Builds only the visitor page, so no admin code is shipped.
//  default      -> dist-public : served by app.public_app (reads picks through /api/public/topics)
//  --mode static -> dist-static : plain files for any static host (picks are copied in as topics.json)
export default defineConfig(({ mode }) => ({
  plugins: [vue()],
  base: mode === "static" ? "./" : "/",
  build: { outDir: mode === "static" ? "dist-static" : "dist-public", rollupOptions: { input: "public.html" } },
}));
