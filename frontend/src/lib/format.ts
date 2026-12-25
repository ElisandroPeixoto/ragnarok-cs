/** Whole zeny with a dot as the thousands separator, e.g. 1234567 becomes 1.234.567z */
export function formatZeny(zeny: number | null | undefined): string {
  return `${Math.trunc(zeny ?? 0).toLocaleString("en-US").replace(/,/g, ".")}z`;
}

export const assetUrl = (path: string | null | undefined): string | undefined => {
  if (!path) return undefined;
  if (path.startsWith("blob:")) return path;   // a sprite put together in memory
  const [file, query] = path.split("?");         // sprite sheets carry their version
  return `/assets/${file.split("/").map(encodeURIComponent).join("/")}${query ? `?${query}` : ""}`;
};
