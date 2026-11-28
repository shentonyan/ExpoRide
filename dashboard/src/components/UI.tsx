import type { ReactNode } from 'react';

export function StatusPill({ passed, label }: { passed: boolean; label?: string }) {
  return (
    <span className={`status-pill ${passed ? 'status-pass' : 'status-fail'}`}>
      <span aria-hidden="true">{passed ? '✓' : '×'}</span>
      {label ?? (passed ? 'Pass' : 'Fail')}
    </span>
  );
}

export function Panel({
  children,
  className = '',
  as: Element = 'section',
}: {
  children: ReactNode;
  className?: string;
  as?: 'section' | 'article' | 'div';
}) {
  return <Element className={`panel ${className}`}>{children}</Element>;
}

export function SectionHeading({
  eyebrow,
  title,
  description,
}: {
  eyebrow?: string;
  title: string;
  description?: string;
}) {
  return (
    <div className="section-heading">
      {eyebrow && <p className="eyebrow">{eyebrow}</p>}
      <h2>{title}</h2>
      {description && <p className="section-description">{description}</p>}
    </div>
  );
}

export function PageHeading({
  eyebrow,
  title,
  description,
}: {
  eyebrow: string;
  title: string;
  description: string;
}) {
  return (
    <div className="page-heading">
      <p className="eyebrow">{eyebrow}</p>
      <h1>{title}</h1>
      <p>{description}</p>
    </div>
  );
}
