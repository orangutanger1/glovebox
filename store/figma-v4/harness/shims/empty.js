const noop = () => {};
const handler = { get: (t, k) => (k === "__esModule" ? true : k === "default" ? proxy : k in t ? t[k] : noopFn) };
function noopFn() { return Promise.resolve(undefined); }
const proxy = new Proxy({}, handler);
module.exports = proxy;
