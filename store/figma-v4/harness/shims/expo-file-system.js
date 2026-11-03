class File { constructor(...p) { this.uri = p.map(String).join("/"); } get exists() { return false; } delete() {} copy() {} create() {} write() {} text() { return ""; } }
class Directory extends File {}
const Paths = { document: "doc", cache: "cache" };
module.exports = { File, Directory, Paths, documentDirectory: "doc/", cacheDirectory: "cache/" };
