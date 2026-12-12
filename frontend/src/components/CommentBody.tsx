import { useState } from 'react';
import { findTextLinks, LinkedText } from './LinkedText';

const GYAZO_PATTERN = /^https:\/\/(?:www\.)?gyazo\.com\/([0-9a-f]{32})(?:[/?#].*)?$/i;

interface CommentLink {
  href: string;
  previewUrl: string;
}

export function CommentBody({ body }: { body: string }) {
  const links = findTextLinks(body);
  const previews = links.flatMap(({ href, start }) => {
    const gyazo = href.match(GYAZO_PATTERN);
    return gyazo ? [{ href, start, previewUrl: `https://i.gyazo.com/${gyazo[1]}.png` }] : [];
  });

  return <div className="comment-body">
    <p><LinkedText text={body} links={links} /></p>
    {previews.length ? <div className="comment-image-list">{previews.map((link) => <CommentImagePreview key={link.start} link={link} />)}</div> : null}
  </div>;
}

function CommentImagePreview({ link }: { link: CommentLink }) {
  const [failed, setFailed] = useState(false);
  if (failed) return null;
  return <a className="comment-image-preview" href={link.href} target="_blank" rel="noreferrer" aria-label="Открыть изображение из комментария">
    <img src={link.previewUrl} alt="Изображение из комментария" loading="lazy" decoding="async" referrerPolicy="no-referrer" onError={() => setFailed(true)} />
  </a>;
}
