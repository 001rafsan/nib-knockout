// Fixed interface text, English only. tx() marks a piece of text with its key, T() is where a translation would go.
export const T = s => s;
export const tx = s => ({ 'data-t': s });
