const fs = require("node:fs");
const path = require("node:path");
const vscode = require("vscode");

/**
 * 将审阅设置写到已有覆盖的语言作用域，优先于用户的同语言设置
 */
async function applyLanguageSettings() {
  const configuration = vscode.workspace.getConfiguration("diffEditor");
  for (const key of ["renderSideBySide", "useInlineViewWhenSpaceIsLimited", "ignoreTrimWhitespace"]) {
    const setting = configuration.inspect(key);
    if (!setting || !Array.isArray(setting.languageIds)) {
      continue;
    }
    for (const languageId of setting.languageIds) {
      const scoped = vscode.workspace.getConfiguration("diffEditor", { languageId });
      if (scoped.get(key) !== setting.workspaceValue) {
        await scoped.update(key, setting.workspaceValue, vscode.ConfigurationTarget.Workspace, true);
      }
    }
  }
}

/**
 * 原子写入扩展状态文件，在 Windows 短暂句柄占用时重试或回退直写。
 * @param {string} resultPath 目标结果文件路径
 * @param {object} payload 要写入的结果对象
 */
function writeResult(resultPath, payload) {
  const serialized = JSON.stringify(payload);
  const tempPath = resultPath + ".tmp";
  fs.writeFileSync(tempPath, serialized);
  for (let attempt = 0; attempt < 5; attempt++) {
    try {
      fs.renameSync(tempPath, resultPath);
      return;
    } catch (error) {
      const code = error && error.code;
      if (code !== "EPERM" && code !== "EACCES" && code !== "EBUSY") {
        try {
          fs.unlinkSync(tempPath);
        } catch {
          // 忽略清理临时文件失败。
        }
        throw error;
      }
      Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 50);
    }
  }
  // 多次重命名仍被占用时直接覆写目标文件并回收临时文件。
  try {
    fs.writeFileSync(resultPath, serialized);
  } finally {
    try {
      fs.unlinkSync(tempPath);
    } catch {
      // 忽略清理临时文件失败。
    }
  }
}

/**
 * VS Code 启动后打开本次单文件或目录 Diff
 */
async function activate() {
  const resultPath = path.join(__dirname, "result.json");
  try {
    const { directory, pairs, title: reviewTitle } = JSON.parse(fs.readFileSync(path.join(__dirname, "review.json"), "utf8"));
    await applyLanguageSettings();

    // 单文件保留原生 Diff，目录用 Changes 编辑器表示缺少一侧的文件。
    const title = (reviewTitle || (directory ? "Diff Review" : path.basename(pairs[0][1]))) + " (Before ↔ After)";
    if (directory) {
      const resources = pairs.map(([before, proposed]) => [
        vscode.Uri.file(proposed || before),
        before ? vscode.Uri.file(before) : undefined,
        proposed ? vscode.Uri.file(proposed) : undefined,
      ]);
      await vscode.commands.executeCommand("vscode.changes", title, resources);
    } else {
      const [before, proposed] = pairs[0];
      await vscode.commands.executeCommand("vscode.diff", vscode.Uri.file(before), vscode.Uri.file(proposed), title);
    }

    // 等实际标签页打开，再报告显示结果。
    // 标签页 API 只枚举两侧都有文件的对比。新增和删除仍在原生编辑器中显示。
    const expectedPaired = pairs.filter(([before, proposed]) => before && proposed).length;
    const deadline = Date.now() + 15000;
    while (Date.now() < deadline) {
      const tab = vscode.window.tabGroups.activeTabGroup.activeTab;
      const paired = tab?.input?.textDiffs?.length;
      const opened = (
        directory
          ? tab?.label.startsWith(title) && (paired === undefined || paired === expectedPaired)
          : tab?.label === title
      );
      if (opened) {
        writeResult(resultPath, {
          status: "opened", title: tab.label, requested: pairs.length, paired,
          host_pid: process.platform === "win32" ? process.ppid : undefined,
        });
        return;
      }
      await new Promise((resolve) => setTimeout(resolve, 100));
    }
    throw new Error("The native Diff tab could not be verified.");
  } catch (error) {
    try {
      writeResult(resultPath, { status: "error", message: String(error) });
    } catch {
      // 状态文件无法写入时避免产生未捕获拒绝。
    }
  }
}

module.exports = { activate };
