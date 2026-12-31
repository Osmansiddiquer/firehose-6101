/* Local server: npm run dev, then open the printed address. Progress is kept until you stop it. */
import http from "node:http";
import {adapt} from "../api/firehose.js";

const env = {
  FIREHOSE_INVITE_CODE: "local-development-code",
  FIREHOSE_INSTRUCTOR_CODE: "local-instructor-code",
  FIREHOSE_SESSION_SIGNING_KEY: "local-development-signing-key-000000",
  ...process.env,
};
const files = new Map(), times = new Map();
const storage = {
  list: async prefix => ({blobs: [...files.keys()].filter(p => p.startsWith(prefix)).map(pathname => ({pathname, uploadedAt: times.get(pathname)})), hasMore: false}),
  get: async path => files.get(path) ?? null,
  put: async (path, value) => { files.set(path, structuredClone(value)); times.set(path, new Date()); },
  del: async path => { files.delete(path); },
};
const port = Number(process.env.PORT || 3000);
http.createServer(async (req, res) => {
  const reply = await adapt(req, env, storage);
  res.statusCode = reply.status;
  for (const [name, value] of reply.headers) if (name !== "set-cookie") res.setHeader(name, value);
  const cookies = reply.headers.getSetCookie();
  if (cookies.length) res.setHeader("set-cookie", cookies);
  res.end(Buffer.from(await reply.arrayBuffer()));
}).listen(port, "127.0.0.1", () => console.log(`http://localhost:${port}  invitation code: ${env.FIREHOSE_INVITE_CODE}`));
