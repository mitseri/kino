// Same-origin copy of YouTube trailer frames: i.ytimg.com sends no CORS headers,
// and the page needs to read the pixels to trim black bars and drop repeated shots.
export async function onRequestGet({params}) {
  const [id, name, extra] = params.path || [];
  if (extra || !/^[\w-]{11}$/.test(id || "") || !/^(maxres|sd)[123]\.jpg$/.test(name || "")) return new Response("Not found", {status: 404});
  const r = await fetch(`https://i.ytimg.com/vi/${id}/${name}`, {cf: {cacheTtl: 86400, cacheEverything: true}});
  if (!r.ok) return new Response("Not found", {status: 404, headers: {"cache-control": "public, max-age=3600"}});
  return new Response(r.body, {headers: {"content-type": "image/jpeg", "cache-control": "public, max-age=604800"}});
}
