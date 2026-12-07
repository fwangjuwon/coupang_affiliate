async function request(path, options) {
  let response;
  try {
    response = await fetch(`/api${path}`, options);
  } catch {
    throw new Error("서버에 연결할 수 없어요.");
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    if (typeof body?.detail === "string") throw new Error(body.detail);
    throw new Error(
      `요청 실패 (HTTP ${response.status}). 백엔드(uvicorn)와 Docker가 켜져 있는지 확인해주세요.`,
    );
  }
  return response.json();
}

const postJson = (path, body) =>
  request(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

export const getBestProducts = (categoryId, limit = 100) =>
  postJson("/tools/best-products", { category_id: categoryId, limit });

export const searchProducts = (keyword) => postJson("/tools/search-products", { keyword });

export const getPublicPage = () => request("/public/topics");

export const savePublicPage = (page) =>
  request("/topics", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(page) });

export const getGoldbox = () => request("/tools/goldbox");

export const createProductDeeplink = (partnerUrl) => postJson("/tools/product-deeplink", { partner_url: partnerUrl });

export const generateContent = (product, channel, style, note) =>
  postJson("/content/generate", { product, channel, style, note });
