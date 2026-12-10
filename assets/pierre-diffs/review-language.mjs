import { i18n } from '@pierre/diffs';
import { DIFF_MESSAGES, UI_MESSAGES, normalizeLanguage } from './review-locales.mjs';

/**
 * 获取当前报告的文案，缺少对应翻译时使用英语。
 * @param {string} key 英语文案
 * @returns {string} 当前语言的文案
 */
export function text(key) {
    const messages = UI_MESSAGES[document.documentElement.lang];
    if (messages !== undefined && Object.hasOwn(messages, key)) {
        return messages[key];
    }
    return key;
}

/**
 * 更新控件的可访问名称和工具提示。
 * @param {HTMLElement} element 控件
 * @param {string} key 英语文案
 */
export function labelControl(element, key) {
    const label = text(key);
    const name = element.dataset.filename ? label + ' ' + element.dataset.filename : label;
    element.setAttribute('aria-label', name);
    if (element.hasAttribute('title')) {
        element.title = label;
    }
}

/**
 * 设置报告语言，并刷新页面标签和差异组件文案。
 * @param {string} language 报告使用的语言
 */
export function setLanguage(language) {
    // 规范化语言标识并同步到文档和差异组件。
    const locale = normalizeLanguage(language);
    document.documentElement.lang = locale;
    i18n.set({ locale, messages: DIFF_MESSAGES[locale] || {} });

    // 刷新页面内带国际化属性的文本、无障碍标签与提示。
    for (const element of document.querySelectorAll('[data-i18n]')) {
        element.textContent = text(element.dataset.i18n);
    }
    for (const element of document.querySelectorAll('[data-label]')) {
        labelControl(element, element.dataset.label);
    }
    for (const element of document.querySelectorAll('[data-title]')) {
        element.title = text(element.dataset.title);
    }
    document.querySelector('#report-language').value = locale;
}
