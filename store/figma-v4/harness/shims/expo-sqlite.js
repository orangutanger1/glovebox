// Web shim: expo-sqlite's sync API on top of sql.js (in-memory). Screenshot harness only.
function clean(p) {
  if (p == null) return [];
  if (Array.isArray(p)) return p.map((v) => (v === undefined ? null : typeof v === "boolean" ? (v ? 1 : 0) : v));
  const o = {};
  for (const k of Object.keys(p)) o[k] = p[k] === undefined ? null : p[k];
  return o;
}
function norm(args) {
  if (args.length === 0) return [];
  if (args.length === 1) {
    const a = args[0];
    return Array.isArray(a) || (a !== null && typeof a === "object") ? a : [a];
  }
  return args;
}
function openDatabaseSync() {
  const SQL = globalThis.__SQL;
  if (globalThis.__DBH) return globalThis.__DBH;
  const db = new SQL.Database();
  const all = (sql, p) => {
    const st = db.prepare(sql);
    st.bind(clean(p));
    const out = [];
    while (st.step()) out.push(st.getAsObject());
    st.free();
    return out;
  };
  const h = {
    execSync(sql) { db.exec(sql); },
    runSync(sql, ...a) {
      const st = db.prepare(sql); st.run(clean(norm(a))); st.free();
      const r = db.exec("SELECT last_insert_rowid()");
      return { changes: db.getRowsModified(), lastInsertRowId: r[0] ? r[0].values[0][0] : 0 };
    },
    getAllSync(sql, ...a) { return all(sql, norm(a)); },
    getFirstSync(sql, ...a) { const r = all(sql, norm(a)); return r.length ? r[0] : null; },
    withTransactionSync(fn) {
      db.exec("SAVEPOINT tx");
      try { fn(); db.exec("RELEASE tx"); } catch (e) { db.exec("ROLLBACK TO tx"); db.exec("RELEASE tx"); throw e; }
    },
    closeSync() {},
    prepareSync(sql) {
      return {
        executeSync(...a) { const rows = all(sql, norm(a)); return { getAllSync: () => rows, getFirstSync: () => rows[0] ?? null, changes: 0 }; },
        finalizeSync() {},
      };
    },
  };
  globalThis.__DBH = h;
  return h;
}
module.exports = { openDatabaseSync, SQLiteDatabase: function () {} };
