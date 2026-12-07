// Owner-side editing of the public page (topics and picks). Not part of the public build.
import { ref } from "vue";
import { getPublicPage, savePublicPage } from "./api";
import { getShortLink } from "./deeplinks";

export const page = ref(null);
export const version = ref(0);
export const status = ref("");
let queue = Promise.resolve();

export async function loadPage() {
  try {
    page.value = await getPublicPage();
  } catch (error) {
    status.value = error.message;
  }
}

// Saves run one at a time and always start from the stored file, so quick clicks can't overwrite each other.
export function updatePage(change) {
  const run = queue.then(async () => {
    status.value = "저장 중…";
    const next = await getPublicPage();
    change(next);
    page.value = await savePublicPage(next);
    version.value += 1;
    status.value = "저장됨";
  });
  queue = run.catch((error) => {
    status.value = error.message;
  });
  return run;
}

export const isPicked = (productId) => page.value?.picks.some((pick) => pick.product_id === productId) ?? false;

export async function addPick(product, group = "") {
  const link = await getShortLink(product.partner_url);
  // Price is not stored: it would go stale on the public page.
  await updatePage((next) => {
    if (next.picks.some((pick) => pick.product_id === product.product_id)) return;
    next.picks.push({
      product_id: product.product_id,
      name: product.name,
      image_url: product.image_url,
      partner_url: link,
      comment: "",
      group, // the keyword it was found with; used as a filter tab on the public page
    });
  });
}

export const removePick = (productId) =>
  updatePage((next) => (next.picks = next.picks.filter((pick) => pick.product_id !== productId)));

export const movePick = (productId, step) =>
  updatePage((next) => {
    const from = next.picks.findIndex((pick) => pick.product_id === productId);
    const to = from + step;
    if (from < 0 || to < 0 || to >= next.picks.length) return;
    const [pick] = next.picks.splice(from, 1);
    next.picks.splice(to, 0, pick);
  });

export const setPickComment = (productId, comment) =>
  updatePage((next) => {
    const pick = next.picks.find((item) => item.product_id === productId);
    if (pick) pick.comment = comment;
  });
