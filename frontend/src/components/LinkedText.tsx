import { Fragment } from 'react';

const URL_PATTERN = /\bhttps?:\/\/[^\s<>"'«»“”‘’]+/gi;
const TRAILING_PUNCTUATION = /[.,!?;:]/;
const OPEN_BRACKETS: Record<string, string> = { '(': ')', '[': ']', '{': '}' };

interface TextLink {
  href: string;
  start: number;
}

function trimUrl(value: string): string {
  // Keep balanced brackets in the URL itself, e.g. /page_(example).
  const balance: Record<string, number> = { ')': 0, ']': 0, '}': 0 };
  for (const char of value) {
    if (char in OPEN_BRACKETS) balance[OPEN_BRACKETS[char]]++;
    else if (char in balance) balance[char]--;
  }
  let end = value.length;
  while (end > 0) {
    const tail = value[end - 1];
    if (TRAILING_PUNCTUATION.test(tail)) end--;
    else if (balance[tail] < 0) { balance[tail]++; end--; }
    else break;
  }
  return value.slice(0, end);
}

export function findTextLinks(text: string): TextLink[] {
  const links: TextLink[] = [];
  for (const match of text.matchAll(URL_PATTERN)) {
    const href = trimUrl(match[0]);
    try {
      const { protocol, hostname } = new URL(href);
      if (hostname && (protocol === 'https:' || protocol === 'http:')) links.push({ href, start: match.index });
    } catch { /* Leave invalid URLs as plain text. */ }
  }
  return links;
}

export function LinkedText({ text, links = findTextLinks(text) }: { text: string; links?: TextLink[] }) {
  let cursor = 0;
  return <>{links.map(({ href, start }) => {
    const before = text.slice(cursor, start);
    cursor = start + href.length;
    return <Fragment key={start}>{before}<a href={href} target="_blank" rel="noopener noreferrer">{href}</a></Fragment>;
  })}{text.slice(cursor)}</>;
}
