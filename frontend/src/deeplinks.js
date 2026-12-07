import { reactive } from "vue";
import { createProductDeeplink } from "./api";

// Short links already created in this browser tab, shared by the cards and the writer panel.
export const shortLinks = reactive({});
const pending = new Map();

export function getShortLink(partnerUrl) {
  if (shortLinks[partnerUrl]) return Promise.resolve(shortLinks[partnerUrl]);
  if (!pending.has(partnerUrl)) {
    pending.set(
      partnerUrl,
      createProductDeeplink(partnerUrl)
        .then((result) => (shortLinks[partnerUrl] = result.deeplink))
        .finally(() => pending.delete(partnerUrl)),
    );
  }
  return pending.get(partnerUrl);
}
