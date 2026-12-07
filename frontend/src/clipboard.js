import { ref } from "vue";

// Copy helper with a short "copied" state, keyed so several buttons can share it.
export function useCopy() {
  const copied = ref("");

  async function copy(key, text) {
    try {
      await navigator.clipboard.writeText(text);
      copied.value = key;
    } catch {
      copied.value = "failed";
    }
    setTimeout(() => (copied.value = ""), 1500);
  }

  return { copied, copy };
}
