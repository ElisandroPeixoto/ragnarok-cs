/** Whole zeny with a dot as the thousands separator, e.g. 1234567 becomes 1.234.567z */
export function formatZeny(zeny: number | null | undefined): string {
  return `${Math.trunc(zeny ?? 0).toLocaleString("en-US").replace(/,/g, ".")}z`;
}

export const assetUrl = (path: string | null | undefined): string | undefined =>
  path ? `/assets/${path.split("/").map(encodeURIComponent).join("/")}` : undefined;
