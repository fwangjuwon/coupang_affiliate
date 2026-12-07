// Turns the editable draft into HTML with the product image, for pasting into a blog editor.
const escapeHtml = (text) =>
  text.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

export function buildPostHtml({ text, imageUrl, link, name }) {
  const lines = text.split("\n").map((line) => line.trim()).filter(Boolean);
  const html = [];
  if (lines[0]?.startsWith("이 포스팅은")) html.push(`<p><small>${escapeHtml(lines.shift())}</small></p>`);
  if (lines.length) html.push(`<h2>${escapeHtml(lines.shift())}</h2>`);

  const anchor = (label) => `<a href="${escapeHtml(link)}" target="_blank" rel="noopener noreferrer">${label}</a>`;
  const image = imageUrl ? `<p>${anchor(`<img src="${escapeHtml(imageUrl)}" alt="${escapeHtml(name)}" width="480">`)}</p>` : "";
  html.push(image);

  for (const line of lines) {
    if (line.includes(link)) html.push(`<p><b>${anchor("상품 링크 (쿠팡 파트너스)")}</b></p>`);
    else if (line.startsWith("■")) html.push(`<h3>${escapeHtml(line.slice(1).trim())}</h3>`);
    else html.push(`<p>${escapeHtml(line)}</p>`);
  }
  return html.join("\n");
}

export async function copyRich(html, text) {
  await navigator.clipboard.write([
    new ClipboardItem({
      "text/html": new Blob([html], { type: "text/html" }),
      "text/plain": new Blob([text], { type: "text/plain" }),
    }),
  ]);
}
