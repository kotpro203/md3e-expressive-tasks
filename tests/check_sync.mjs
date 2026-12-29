import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";

// Run the actual QML callback without requiring a KDE Plasma session.
const source = fs.readFileSync(new URL("../contents/ui/main.qml", import.meta.url), "utf8");
const start = source.indexOf("    function applyJson(raw)");
const end = source.indexOf("    function escapeLoneSurrogates", start);
assert.ok(start !== -1 && end > start);
const root = {hasSynced: false, lastSyncedJson: "", lastGoodJson: "", fileCorrupt: false};
const m3 = {seedHue: 0.75};
let tasks = [];
const context = vm.createContext({
    root, m3, console: {warn() {}},
    applyTasks(value) { tasks = JSON.parse(JSON.stringify(value)); }
});
vm.runInContext(source.slice(start, end), context);
const valid = JSON.stringify({seedHue: 0.3, tasks: [{text: "legacy", done: true}]});
context.applyJson(valid);
assert.deepEqual(tasks, [{taskId: "legacy-0", text: "legacy", done: true}]);
for (const malformed of [
    [{text: "valid"}, null],
    [{text: "valid"}, {text: 42}],
    [{taskId: "a", text: "first"}, {taskId: "a", text: "second"}],
    [{taskId: 123, text: "bad ID"}],
]) {
    const raw = JSON.stringify({seedHue: 0.6, tasks: malformed});
    context.applyJson(raw);
    assert.equal(root.fileCorrupt, true);
    assert.equal(root.lastGoodJson, valid);
    assert.equal(root.lastSyncedJson, raw);
    assert.equal(m3.seedHue, 0.3);
    assert.deepEqual(tasks, [{taskId: "legacy-0", text: "legacy", done: true}]);
}
context.applyJson(valid);
assert.equal(root.fileCorrupt, false);
assert.deepEqual(tasks, [{taskId: "legacy-0", text: "legacy", done: true}]);
console.log("Sync regression checks passed");
