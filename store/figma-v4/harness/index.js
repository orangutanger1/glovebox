// Screenshot harness entry (web only): load sql.js, then the app.
const initSqlJs = require("sql.js/dist/sql-asm.js");
initSqlJs().then((SQL) => {
  globalThis.__SQL = SQL;
  require("expo-router/entry");
});
