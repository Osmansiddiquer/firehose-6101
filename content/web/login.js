/* Says clearly when the student is no longer logged in, for example when the login ran
 * out while a page was open. window.firehoseLoggedOut() checks, and shows the box. */
(() => {
  "use strict";
  let last = 0;
  const show = () => {
    if (document.querySelector(".fh-login")) return;
    const box = Object.assign(document.createElement("div"), {className: "fh-login"});
    box.setAttribute("role", "alert");
    const lab = document.querySelector("[data-lab-download]");
    box.innerHTML = `<strong>You are not logged in.</strong>
<p>Please <a href="${location.pathname}">log in</a> for full access, and so that your work can be saved.
Use your recovery key if you have one, so that you get your earlier progress back.</p>
${lab ? "<p>Before you leave this page, press <strong>Download lab.py</strong> to keep a copy of your code.</p>" : ""}`;
    document.querySelector("h1.cs_content_header, h1")?.before(box);
  };
  window.firehoseLoggedOut = async () => {
    last = Date.now();
    const reply = await fetch("/api/local-config", {cache: "no-store"}).catch(() => null);
    if (reply?.status === 401) show();
    else if (reply?.ok) document.querySelector(".fh-login")?.remove();
    return reply?.status === 401;
  };
  // Check again when the student comes back to the page, at most once a minute.
  document.addEventListener("visibilitychange", () => { if (!document.hidden && Date.now() - last > 60000) window.firehoseLoggedOut(); });
  addEventListener("pageshow", event => { if (event.persisted) window.firehoseLoggedOut(); });
})();
