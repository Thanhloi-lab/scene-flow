// The frame size: #root's data-width and data-height, which build.py writes from meta.json "format".
// Without a page, as in Node tests, the 9:16 frame applies.
const root = globalThis.document?.getElementById("root");
export const W = Number(root?.dataset.width) || 1080;
export const H = Number(root?.dataset.height) || 1920;
