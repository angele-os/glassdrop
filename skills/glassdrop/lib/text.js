// Split text into words and letters without innerHTML. Inline elements (em, br, a...) are kept.
// A visually hidden copy keeps the original sentence for assistive technology; the split spans are hidden from it.
const graphemes = (text) => ('Segmenter' in Intl
  ? Array.from(new Intl.Segmenter(undefined, { granularity: 'grapheme' }).segment(text), (s) => s.segment)
  : Array.from(text));

function make(tag, className, text) {
  const node = document.createElement(tag);
  node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

export { graphemes };

export function splitText(element, { letters = true } = {}) {
  const original = Array.from(element.childNodes);
  const words = [], chars = [];
  const hidden = make('span', 'gd-sr', element.textContent.replace(/\s+/g, ' ').trim());
  const visual = make('span', 'gd-split');
  visual.setAttribute('aria-hidden', 'true');

  function split(node) {
    if (node.nodeType === Node.TEXT_NODE) {
      const out = document.createDocumentFragment();
      for (const part of node.textContent.split(/(\s+)/)) {
        if (!part) continue;
        if (/^\s+$/.test(part)) { out.append(' '); continue; }
        const word = make('span', 'gd-word');
        if (letters) {
          for (const g of graphemes(part)) { const c = make('span', 'gd-char', g); word.append(c); chars.push(c); }
        } else word.textContent = part;
        words.push(word);
        out.append(word);
      }
      return out;
    }
    const copy = node.cloneNode(false);
    for (const child of node.childNodes) copy.append(split(child));
    return copy;
  }

  for (const node of original) visual.append(split(node));
  element.replaceChildren(hidden, visual);
  return { words, chars, restore() { element.replaceChildren(...original); } };
}
