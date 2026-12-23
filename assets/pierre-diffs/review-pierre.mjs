import { setupMobileReview } from './review-mobile.mjs';
import { CodeView, DEFAULT_CODE_VIEW_FILE_METRICS, getFiletypeFromFileName, parsePatchFiles } from '@pierre/diffs';
import { FileTree } from '@pierre/trees';
import { setIcon, setupThemeMenu } from './review-theme.mjs';
import { labelControl, setLanguage, text } from './review-language.mjs';
import { setupSidebar } from './review-sidebar.mjs';
import { createCopyPathControl } from './review-copy.mjs';
import { decompressGzipText, fullFileKey, loadFullFile } from './review-full-files.mjs';

const gitStatuses = {
    new: 'added',
    deleted: 'deleted',
    change: 'modified',
    'rename-pure': 'renamed',
    'rename-changed': 'renamed',
};


/** 客户端的差异文本选择规则和文件标题尺寸。 */
const diffStyles = [
    // WebView 缩小文字时，标题仍需保留 CodeView 定位使用的高度。
    `[data-diffs-header] { block-size: ${DEFAULT_CODE_VIEW_FILE_METRICS.diffHeaderHeight}px; }`,
    ':host { user-select: none; }',
    '[data-content] [data-line] { user-select: text; }',
].join('\n');

/**
 * 生成可供文件树使用的路径。文件与目录同名时，仅给树中的文件名加标记。
 * @param {import('@pierre/diffs').FileDiffMetadata[]} files 补丁中的变更文件
 * @returns {Map<string, import('@pierre/diffs').FileDiffMetadata>} 树路径与文件差异的映射
 */
function mapTreePaths(files) {
    // 单个快照内路径唯一。对比前后，同一路径可能分别是文件和目录。
    const filePaths = new Set(files.map((file) => file.name));
    const directories = new Set();
    for (const path of filePaths) {
        for (const separator of path.matchAll(/\//g)) {
            directories.add(path.slice(0, separator.index));
        }
    }

    // 为冲突的文件留出独立的树条目。差异标题仍由原始路径生成。
    const fileTag = ' (' + text('file') + ')';
    const byPath = new Map();
    for (const file of files) {
        let path = file.name;
        if (directories.has(path) || byPath.has(path)) {
            do {
                path += fileTag;
            } while (directories.has(path) || filePaths.has(path) || byPath.has(path));
        }
        byPath.set(path, file);
    }
    return byPath;
}

/**
 * 返回应用了折叠状态的差异项。状态变化时更新版本供 CodeView 重新渲染。
 * @param {import('@pierre/diffs').CodeViewDiffItem} item 当前文件差异项
 * @param {boolean} collapsed 是否折叠正文
 * @returns {import('@pierre/diffs').CodeViewDiffItem} 应用状态后的差异项
 */
function withFoldState(item, collapsed) {
    if (item.collapsed === collapsed) {
        return item;
    }

    return { ...item, collapsed, version: item.version + 1 };
}

/**
 * 返回文件行尾变更元信息的查找键，在规范化与原始补丁之间保持稳定。
 * @param {import('@pierre/diffs').FileDiffMetadata} file 当前文件的差异
 * @returns {string} 行尾变更映射键
 */
function eolChangeKey(file) {
    return JSON.stringify([file.prevName ?? file.name, file.name]);
}

/**
 * 格式化行尾徽标显示的格式名，仅对 Mixed 做界面本地化。
 * @param {string} kind 行尾类型名称
 * @returns {string} 本地化后的展示文本
 */
function formatEolKind(kind) {
    return kind === 'Mixed' ? text('Mixed') : kind;
}

/**
 * 为行尾徽标写入当前语言的展示文本、提示和无障碍名称。
 * @param {HTMLElement} badge 行尾徽标节点
 * @param {{before: string, after: string, eolOnly: boolean}} eol 行尾变化元信息
 */
function applyEolBadgeCopy(badge, eol) {
    const transition = formatEolKind(eol.before) + ' \u2192 ' + formatEolKind(eol.after);
    const prefix = eol.eolOnly ? text('Line endings only') : text('Line endings changed');
    const lang = document.documentElement.lang;
    const separator = lang.startsWith('zh') || lang === 'ja' ? '\uff1a' : ': ';
    const description = prefix + separator + transition;
    badge.textContent = transition;
    badge.title = description;
    badge.setAttribute('aria-label', description);
}

/**
 * 打开当前报告，将文件导航、差异列表和显示选项交给 Pierre 组件。
 */
async function openReview() {
    setLanguage(document.documentElement.lang);
    // 差异组件从补丁读取文件名，复制按钮使用对应的原项目位置。
    const {
        patch,
        sourceLocation,
        fullFiles,
        plainTextLanguages,
        eolChanges,
        altPatch,
        initialIgnoreEol,
    } = JSON.parse(document.querySelector('#review-data').textContent);
    const plainTextLanguageNames = new Set(plainTextLanguages);

    /**
     * 解析补丁并应用纯文本语法降级，返回文件差异列表与树路径映射。
     * @param {string} rawPatch Git 补丁文本
     * @returns {{files: import('@pierre/diffs').FileDiffMetadata[], fileByPath: Map<string, import('@pierre/diffs').FileDiffMetadata>, paths: string[], foldablePaths: string[]}} 解析结果
     */
    function preparePatchView(rawPatch) {
        const parsedFiles = parsePatchFiles(rawPatch, { throwOnError: true }).flatMap((entry) => entry.files);
        if (parsedFiles.length === 0) {
            throw new Error('Pierre Diffs found no files in the patch.');
        }

        // 将配置为纯文本的语法标记为 text，避免高亮器请求报告中省去的语法模块。
        for (const file of parsedFiles) {
            const language = file.lang ?? getFiletypeFromFileName(file.name);
            const previousLanguage = file.lang ?? getFiletypeFromFileName(file.prevName ?? file.name);
            if (plainTextLanguageNames.has(language) || plainTextLanguageNames.has(previousLanguage)) {
                file.lang = 'text';
            }
        }

        const mapped = mapTreePaths(parsedFiles);
        const mappedPaths = [...mapped.keys()];
        return {
            files: parsedFiles,
            fileByPath: mapped,
            paths: mappedPaths,
            foldablePaths: mappedPaths.filter((path) => mapped.get(path).hunks.length > 0),
        };
    }

    const initialView = preparePatchView(patch);
    let currentView = initialView;
    let showingInitial = true;
    let viewGeneration = 0;
    let cachedAltView;
    let loadingAltPatch = false;
    const eolCount = eolChanges === undefined ? 0 : Object.keys(eolChanges).length;
    const pane = document.querySelector('#diff-pane');
    const treeHost = document.querySelector('#file-tree');
    const layoutToggle = document.querySelector('#layout-toggle');
    const settings = document.querySelector('#display-settings');
    const languageMenu = document.querySelector('#report-language');
    const foldAll = document.querySelector('#fold-all');
    const inlineDiff = document.querySelector('#inline-diff');
    const background = document.querySelector('#background');
    const fontSizeMenu = document.querySelector('#diff-font-size');
    const wrap = document.querySelector('#wrap');
    const ignoreEolRow = document.querySelector('#ignore-eol-row');
    const ignoreEolToggle = document.querySelector('#ignore-eol');
    const lineNumbers = document.querySelector('#line-numbers');
    if (altPatch !== undefined) {
        ignoreEolRow.hidden = false;
        ignoreEolToggle.checked = initialIgnoreEol !== false;
    }
    const viewer = new CodeView();
    let resolveFirstDiff;
    const firstDiffReady = new Promise((resolve) => {
        resolveFirstDiff = resolve;
    });
    // 侧栏切换和默认差异布局使用 review-chrome.css 的紧凑布局断点。
    const compact = matchMedia('(max-width: 48rem), (max-height: 31rem) and (pointer: coarse)');
    let layout = compact.matches ? 'unified' : 'split';
    let layoutChosen = false;
    const closeFilesDrawer = setupMobileReview(compact);
    let themeOptions;

    const loadingFullFiles = new Set();
    let headerFocus;
    // CodeView 重绘文件标题时，将焦点还给触发重绘的操作。
    const headerFocusObserver = new MutationObserver(() => {
        if (document.activeElement === document.body) {
            const rendered = viewer.getRenderedItems().find((entry) => entry.id === headerFocus.id);
            rendered?.element.querySelector(headerFocus.selector)?.focus({ preventScroll: true });
        }
    });

    /**
     * 记录应在重绘后恢复焦点的文件操作。
     * @param {string} id 文件差异项的标识
     * @param {string} selector 文件标题内按钮的选择器
     */
    function rememberHeaderFocus(id, selector) {
        headerFocus = { id, selector };
        headerFocusObserver.observe(pane, { childList: true, subtree: true });
    }

    /**
     * 用户离开文件显示按钮时结束焦点跟踪。
     * @param {Event} event 进入焦点或按下指针的事件
     */
    function stopHeaderFocus(event) {
        if (!(event.target instanceof Element) || !event.target.closest('button.file-fold, button.file-full-toggle')) {
            headerFocusObserver.disconnect();
        }
    }


    /**
     * 同步批量按钮的展开状态。部分文件已折叠时，按钮用于展开全部。
     */
    function updateFoldAll() {
        const expanded = currentView.foldablePaths.every((path) => !viewer.getItem(path).collapsed);
        const label = expanded ? 'Collapse all' : 'Expand all';
        foldAll.setAttribute('aria-expanded', String(expanded));
        labelControl(foldAll, label);
        setIcon(foldAll, expanded ? 'fold-all' : 'unfold-all');
    }

    /**
     * 为文件标题提供折叠按钮。没有文本差异时显示横杠，保持标题对齐。
     * @param {import('@pierre/diffs').FileDiffMetadata} fileDiff 当前文件的差异
     * @param {object} context 当前文件项的渲染上下文
     * @returns {HTMLButtonElement|HTMLSpanElement} 折叠按钮或静态占位
     */
    function renderFoldPrefix(fileDiff, { item }) {
        if (fileDiff.hunks.length === 0) {
            const placeholder = document.createElement('span');
            placeholder.className = 'file-fold-placeholder';
            placeholder.setAttribute('aria-hidden', 'true');
            return placeholder;
        }

        // 复用顶部工具栏的图标节点结构，让颜色和大小跟随当前主题。
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'file-fold';
        button.setAttribute('data-label', 'Toggle diff');
        button.dataset.filename = fileDiff.name;
        labelControl(button, 'Toggle diff');
        button.setAttribute('aria-expanded', String(!item.collapsed));
        button.append(foldAll.querySelector('svg').cloneNode(true));
        setIcon(button, 'chevron');
        button.addEventListener('click', () => {
            rememberHeaderFocus(item.id, 'button.file-fold');
            const current = viewer.getItem(item.id);
            viewer.updateItem(withFoldState(current, !current.collapsed));
            updateFoldAll();
        });

        return button;
    }


    /**
     * 在文件名后提供复制原项目绝对路径的按钮。
     * @param {import('@pierre/diffs').FileDiffMetadata} fileDiff 当前文件的差异
     * @returns {HTMLElement|undefined} 有原项目位置时返回复制控件。
     */
    function renderCopyFilePath(fileDiff) {
        if (sourceLocation === null) {
            return undefined;
        }

        const path = (
            sourceLocation.separator === null
                ? sourceLocation.path
                : sourceLocation.path + fileDiff.name.replaceAll('/', sourceLocation.separator)
        );
        return createCopyPathControl(path, fileDiff.name);
    }

    /**
     * 提供同一文件的全文切换按钮。评审区的折叠控制和文件路径复制仍各自独立。
     * @param {import('@pierre/diffs').CodeViewDiffItem} item 当前差异项
     * @param {import('@pierre/diffs').FileDiffMetadata} compact 默认差异
     * @param {string} encoded 已压缩的完整上下文
     * @returns {HTMLElement} 全文按钮及错误提示
     */
    function renderFullFileControl(item, compact, encoded) {
        const control = document.createElement('span');
        control.className = 'file-full-content';
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'icon-button file-full-toggle';
        button.dataset.label = 'Show full file';
        button.dataset.filename = compact.name;
        button.title = '';
        labelControl(button, button.dataset.label);
        button.setAttribute('aria-pressed', String(item.fileDiff !== compact));
        button.append(foldAll.querySelector('svg').cloneNode(true));
        setIcon(button, 'full-file');

        const message = document.createElement('span');
        message.className = 'file-action-message';
        message.setAttribute('role', 'status');
        control.append(button, message);

        button.addEventListener('click', async () => {
            if (loadingFullFiles.has(item.id)) {
                return;
            }

            // 只读取被点击文件的正文。加载时仍可折叠或浏览其他文件。
            loadingFullFiles.add(item.id);
            button.setAttribute('aria-busy', 'true');
            delete message.dataset.i18n;
            message.textContent = '';
            try {
                const generation = viewGeneration;
                const opening = item.fileDiff === compact;
                const next = opening ? await loadFullFile(encoded) : compact;
                // 若异步解压全文期间用户切换了行尾显示模式，放弃过期结果避免覆盖新视图。
                if (generation !== viewGeneration) {
                    return;
                }
                // 大文件展开时跳过语法高亮，减少浏览器主线程上的处理时间。
                if (opening) {
                    const fullLineCount = Math.max(next.additionLines.length, next.deletionLines.length);
                    if (fullLineCount > 5000) {
                        next.lang = 'text';
                    } else if (compact.lang !== undefined) {
                        next.lang = compact.lang;
                    }
                }
                const current = viewer.getItem(item.id);
                if (document.activeElement === button) {
                    rememberHeaderFocus(item.id, 'button.file-full-toggle');
                }
                viewer.updateItem({
                    ...current,
                    fileDiff: next,
                    collapsed: current.collapsed && !(opening && item.collapsed),
                    version: current.version + 1,
                });
                updateFoldAll();
            } catch {
                message.dataset.i18n = 'Unable to show full file';
                message.textContent = text('Unable to show full file');
            } finally {
                loadingFullFiles.delete(item.id);
                button.removeAttribute('aria-busy');
            }
        });
        return control;
    }

    /**
     * 显示文件的可用操作。全文数据仅随启用了全文的报告提供。
     * @param {import('@pierre/diffs').FileDiffMetadata} fileDiff 当前显示的差异
     * @param {object} context 文件项的渲染上下文
     * @returns {HTMLElement|undefined} 文件名后的操作
     */
    function renderHeaderActions(fileDiff, { item }) {
        const copy = renderCopyFilePath(fileDiff);
        const compact = currentView.fileByPath.get(item.id);
        if (compact === undefined) {
            return copy;
        }
        // 切换至备用行尾模式后，仅对未涉及行尾变化的文件保留全文按钮。
        if (!showingInitial && eolChanges !== undefined && eolChanges[eolChangeKey(compact)] !== undefined) {
            return copy;
        }
        const encoded = fullFiles[fullFileKey(compact)];
        if (encoded === undefined) {
            return copy;
        }

        const actions = document.createElement('span');
        actions.className = 'file-header-actions';
        actions.append(renderFullFileControl(item, compact, encoded));
        if (copy) {
            actions.append(copy);
        }

        // 将反馈放在按钮组右侧，避免覆盖旁边的操作按钮。
        const messages = document.createElement('span');
        messages.className = 'file-action-messages';
        messages.append(...actions.querySelectorAll('.file-action-message'));
        actions.append(messages);
        return actions;
    }

    /**
     * 在文件头统计数字旁显示行尾格式变化徽标。
     * @param {import('@pierre/diffs').FileDiffMetadata} fileDiff 当前文件的差异
     * @returns {HTMLElement|undefined} 行尾徽标节点
     */
    function renderHeaderMetadata(fileDiff) {
        const eol = eolChanges[eolChangeKey(fileDiff)];
        if (eol === undefined) {
            return undefined;
        }

        const badge = document.createElement('span');
        badge.className = 'file-eol-badge';
        badge.dataset.eolBefore = eol.before;
        badge.dataset.eolAfter = eol.after;
        badge.dataset.eolOnly = eol.eolOnly ? '1' : '0';
        applyEolBadgeCopy(badge, eol);
        return badge;
    }

    /**
     * 切换界面语言后刷新已挂载的行尾徽标文本与提示。
     */
    function updateEolBadges() {
        for (const badge of pane.querySelectorAll('.file-eol-badge')) {
            applyEolBadgeCopy(badge, {
                before: badge.dataset.eolBefore,
                after: badge.dataset.eolAfter,
                eolOnly: badge.dataset.eolOnly === '1',
            });
        }
    }

    /**
     * 将布局、主题和显示设置应用到文件差异列表。
     */
    function updateDisplay() {
        // 正文行高与虚拟列表的定位步长必须一致。
        const fontSize = Number(fontSizeMenu.value);
        const lineHeight = Math.round(fontSize * DEFAULT_CODE_VIEW_FILE_METRICS.lineHeight / 13);
        pane.style.setProperty('--diffs-font-size', fontSize + 'px');
        pane.style.setProperty('--diffs-line-height', lineHeight + 'px');

        // 应用布局和显示选项。
        viewer.setOptions({
            itemMetrics: { lineHeight },
            ...themeOptions,
            diffStyle: layout,
            diffIndicators: settings.querySelector('input[name="indicators"]:checked').value,
            lineDiffType: inlineDiff.value,
            disableBackground: !background.checked,
            overflow: wrap.checked ? 'wrap' : 'scroll',
            disableLineNumbers: !lineNumbers.checked,
            enableLineSelection: true,
            unsafeCSS: diffStyles,
            stickyHeaders: true,
            /**
             * 文件差异提交到页面后的回调。
             */
            onPostRender(_node, _instance, phase, { item }) {
                if (phase === 'mount' && item.id === currentView.paths[0]) {
                    resolveFirstDiff();
                }
            },
            renderHeaderPrefix: renderFoldPrefix,
            renderHeaderFilenameSuffix: fullFiles === undefined ? renderCopyFilePath : renderHeaderActions,
            ...(eolChanges !== undefined ? { renderHeaderMetadata } : {}),
            hunkSeparators: 'line-info-basic',
            layout: { gap: 1, paddingTop: 0, paddingBottom: 12 },
        });
    }


    /**
     * 同步当前布局的说明与工具栏图标。
     */
    function updateLayoutLabel() {
        const label = layout === 'split' ? 'Switch to unified layout' : 'Switch to split layout';
        labelControl(layoutToggle, label);
        setIcon(layoutToggle, layout);
    }

    // 差异按补丁顺序排列。CodeView 只渲染滚动区域附近的内容。
    viewer.setup(pane);
    await setupThemeMenu(treeHost, (options) => {
        themeOptions = options;
        updateDisplay();
    });
    viewer.setItems(Array.from(currentView.fileByPath, ([id, fileDiff]) => ({
        id, type: 'diff', fileDiff, collapsed: false, version: 0,
    })));

    /**
     * 展开并定位选中文件的差异。目录和空选区不改变右侧滚动位置。
     * @param {string|undefined} path 文件树路径
     */
    function scrollToFile(path) {
        if (currentView.fileByPath.has(path)) {
            closeFilesDrawer();
            const item = viewer.getItem(path);
            if (item.collapsed) {
                viewer.updateItem(withFoldState(item, false));
                updateFoldAll();
            }

            viewer.scrollTo({ type: 'item', id: path, align: 'start' });
        }
    }

    /**
     * 再次激活已选中的文件时重新定位，因为文件树不会发出选区变化通知。
     * @param {MouseEvent|KeyboardEvent} event 树行的激活事件
     */
    function revisitSelectedFile(event) {
        if (
            (event.type === 'keydown' && event.key !== 'Enter') ||
            (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) ||
            !(event.target instanceof Element)
        ) {
            return;
        }

        const row = event.target.closest('button[data-item-type="file"][aria-selected="true"]');
        if (row) {
            scrollToFile(row.dataset.itemPath);
        }
    }

    // 文件树与差异列表共用路径标识，选择已折叠的文件也能定位其标题。
    const entries = Array.from(currentView.fileByPath, ([path, file]) => ({ path, status: gitStatuses[file.type] }));
    const tree = new FileTree({
        paths: currentView.paths,
        gitStatus: entries,
        search: true,
        unsafeCSS: [
            ':host { user-select: none; }',
            'input { user-select: text; }',
            // Pierre Trees 保留搜索输入节点，只在搜索打开时给它留出空间。
            '[data-file-tree-search-container][data-open="false"] { display: none; }',
            // 手机文件名直接参与行内排版，只在超过内容区时加末尾省略号。
            `@media ${compact.media} {
                [data-item-section="content"] {
                    flex: 1 1 0;
                    white-space: pre;
                    text-overflow: ellipsis;
                }
                /* 将组件分段的标签还原为一行，由浏览器统一处理省略。 */
                [data-item-flattened-subitems],
                [data-item-flattened-subitem],
                [data-truncate-group-container],
                [data-truncate-segment-priority],
                [data-truncate-container],
                [data-truncate-grid],
                :where([data-truncate-grid]) > div,
                [data-truncate-content="visible"] {
                    display: contents;
                    direction: inherit;
                    white-space: inherit;
                }
                [data-truncate-content="overflow"],
                [data-truncate-marker-cell],
                [data-truncate-fill],
                [data-item-section="decoration"]:empty {
                    display: none;
                }
            }`,
        ].join('\n'),
        initialExpansion: 'open',
        initialSelectedPaths: [currentView.paths[0]],
        /**
         * 将选中的文件定位到差异区顶部。
         * @param {readonly string[]} selectedPaths 当前选中的路径
         */
        onSelectionChange(selectedPaths) {
            scrollToFile(selectedPaths.at(-1));
        },
    });
    tree.render({ containerWrapper: treeHost });
    // 在树组件处理选区之前判断这次是否在重选。Shadow DOM 内仍能拿到具体行。
    const treeRoot = tree.getFileTreeContainer().shadowRoot;
    treeRoot.addEventListener('click', revisitSelectedFile, { capture: true });
    treeRoot.addEventListener('keydown', revisitSelectedFile, { capture: true });
    const sidebar = setupSidebar(tree, entries, currentView.files, eolCount);

    /**
     * 按“忽略行尾差异”开关状态在规范化补丁与原始补丁之间切换展示。
     */
    async function applyIgnoreEolToggle() {
        if (altPatch === undefined || loadingAltPatch) {
            return;
        }

        const wantInitial = ignoreEolToggle.checked === (initialIgnoreEol !== false);
        if (wantInitial === showingInitial) {
            return;
        }

        // 首次切换到备用补丁时按需解压并缓存解析结果。
        let nextView;
        if (wantInitial) {
            nextView = initialView;
        } else if (cachedAltView !== undefined) {
            nextView = cachedAltView;
        } else {
            loadingAltPatch = true;
            ignoreEolToggle.disabled = true;
            try {
                const decodedPatch = await decompressGzipText(altPatch);
                cachedAltView = preparePatchView(decodedPatch);
                nextView = cachedAltView;
            } catch (error) {
                console.error(error);
                ignoreEolToggle.checked = showingInitial === (initialIgnoreEol !== false);
                return;
            } finally {
                loadingAltPatch = false;
                ignoreEolToggle.disabled = false;
            }
        }

        viewGeneration += 1;
        showingInitial = wantInitial;
        currentView = nextView;
        const nextItems = Array.from(currentView.fileByPath, ([id, fileDiff]) => {
            const previous = viewer.getItem(id);
            const collapsed = previous !== undefined && fileDiff.hunks.length > 0 ? previous.collapsed : false;
            const version = previous !== undefined ? previous.version + 1 : 0;
            return { id, type: 'diff', fileDiff, collapsed, version };
        });
        viewer.setItems(nextItems);

        const nextEntries = Array.from(currentView.fileByPath, ([path, file]) => ({
            path,
            status: gitStatuses[file.type],
        }));
        sidebar.updateData(nextEntries, currentView.files);
        foldAll.hidden = currentView.foldablePaths.length === 0;
        updateFoldAll();
    }

    // 连接布局、批量折叠和显示设置。
    layoutToggle.addEventListener('click', () => {
        layoutChosen = true;
        layout = layout === 'split' ? 'unified' : 'split';
        updateLayoutLabel();
        updateDisplay();
    });
    compact.addEventListener('change', () => {
        if (!layoutChosen) {
            layout = compact.matches ? 'unified' : 'split';
            updateLayoutLabel();
            updateDisplay();
        }
    });
    updateLayoutLabel();
    foldAll.hidden = currentView.foldablePaths.length === 0;
    updateFoldAll();
    foldAll.addEventListener('click', () => {
        const collapsed = foldAll.getAttribute('aria-expanded') === 'true';
        viewer.setItems(currentView.paths.map((path) => {
            const item = viewer.getItem(path);
            if (item.fileDiff.hunks.length === 0) {
                return item;
            }
            return withFoldState(item, collapsed);
        }));
        updateFoldAll();
    });

    /**
     * 按字号菜单中的相邻档位调整正文和行号。
     * @param {number} direction 放大传 1，缩小传 -1
     */
    function stepFontSize(direction) {
        const index = fontSizeMenu.selectedIndex + direction;
        if (index < 0 || index >= fontSizeMenu.options.length) {
            return;
        }

        fontSizeMenu.selectedIndex = index;
        updateDisplay();
    }

    // 滚轮只在差异区接管缩放。到达字号上下限时也要阻止整页缩放。
    pane.addEventListener('wheel', (event) => {
        if ((!event.ctrlKey && !event.metaKey) || event.altKey || event.shiftKey || event.deltaY === 0 || !event.cancelable) {
            return;
        }

        event.preventDefault();
        stepFontSize(event.deltaY < 0 ? 1 : -1);
    }, { passive: false });

    // 加号所在的主键常与等号共用。按键值匹配也能识别数字小键盘。
    document.addEventListener('keydown', (event) => {
        if ((!event.ctrlKey && !event.metaKey) || event.altKey || event.isComposing || event.defaultPrevented) {
            return;
        }

        if (event.key === '+' || event.key === '=') {
            event.preventDefault();
            stepFontSize(1);
        } else if (event.key === '-') {
            event.preventDefault();
            stepFontSize(-1);
        }
    });

    settings.addEventListener('change', (event) => {
        if (event.target === languageMenu) {
            // 界面语言可以重选，但不会改变主题、当前文件或选区。
            setLanguage(languageMenu.value);
            updateLayoutLabel();
            updateFoldAll();
            sidebar.updateLanguage();
            updateEolBadges();
        } else if (event.target === ignoreEolToggle) {
            void applyIgnoreEolToggle();
        } else {
            updateDisplay();
        }
    });

    document.addEventListener('focusin', stopHeaderFocus);
    document.addEventListener('pointerdown', stopHeaderFocus);

    await firstDiffReady;
}

const status = document.querySelector('#report-status');
openReview().then(() => {
    document.querySelector('.toolbar').inert = false;
    document.querySelector('.review').inert = false;
    status.hidden = true;
}).catch((error) => {
    status.removeAttribute('data-loading');
    status.querySelector('#report-status-message').textContent = text('Unable to display this review.');
    console.error(error);
});
