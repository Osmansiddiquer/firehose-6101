/* Links to MIT's course site look like links within Firehose, so they first open a notice. */
const MIT = "https://py.mit.edu/";
const escape = text => text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");

export function markMitLinks(html) {
  return html.replace(/(<a\b[^>]*?\bhref=)(["'])https?:\/\/py\.mit\.edu\/?([^"']*)\2([^>]*>)([\s\S]*?)<\/a>/g, (_, start, quote, rest, end, label) => {
    const target = MIT + rest.replaceAll("&amp;", "&");
    return `${start}${quote}/leaving?to=${encodeURIComponent(target)}${quote}${end}${label} <small>(MIT site)</small></a>`;
  });
}

/* The notice page, or null if the address is not on MIT's course site. */
export function leavingPage(to) {
  let url;
  try { url = new URL(to); } catch { return null; }
  if (url.origin + "/" !== MIT || url.username || url.password) return null;
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Leaving Firehose</title><style>body{margin:0;font:17px/1.55 system-ui,sans-serif;color:#111;background:#fff}header{background:#0550bd;color:#fff;padding:.7em 1.2em;font-weight:700;font-size:1.3em}
main{max-width:36em;margin:3em auto;padding:0 1.2em}code{overflow-wrap:anywhere}.go{display:flex;flex-wrap:wrap;gap:.8em;margin-top:1.6em}.go a{padding:.6em 1.1em;border:1px solid #0550bd;border-radius:4px;color:#0550bd;text-decoration:none}
.go a:first-child{background:#0550bd;color:#fff}a:focus-visible{outline:3px solid #f5a623}</style></head><body><header>Firehose 6.101</header>
<main><h1>You are leaving Firehose</h1><p>This link goes to MIT's own 6.101 website. It looks a lot like Firehose, but it is a different site:</p>
<ul><li>Your Firehose work and progress are not there.</li><li>Its deadlines, sign-in, submissions and office hours are for MIT students.</li></ul>
<p>Address: <code>${escape(url.href)}</code></p>
<p class="go"><a href="/fall26" id="stay">Stay on Firehose</a><a href="${escape(url.href)}" rel="noreferrer">Continue to MIT's site</a></p></main>
<script>document.getElementById("stay").onclick=function(e){if(history.length>1){e.preventDefault();history.back()}}</script></body></html>`;
}
