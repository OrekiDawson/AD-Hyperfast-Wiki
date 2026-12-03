/** Staging-only pure resolver. Does not listen for requests and cannot deploy. */
export function stagedRedirect(input, manifest) {
  let url;
  try {
    url = new URL(input, manifest.source_origin);
  } catch {
    return null;
  }
  if (url.origin !== manifest.source_origin || url.username || url.password) return null;
  const key = url.pathname.replace(/%[a-f0-9]{2}/gi, item => item.toUpperCase());
  if (!Object.hasOwn(manifest.paths, key)) return null;
  const dest = new URL(manifest.paths[key].target_url);
  if (dest.origin !== manifest.destination_origin || !dest.pathname.startsWith('/wiki/')) return null;
  for (const [name, value] of url.searchParams) {
    if (/^utm_[a-z0-9_]+$/i.test(name)) dest.searchParams.append(name, value);
  }
  if (url.hash) dest.hash = url.hash;
  return dest.href;
}
