import { useEffect, useId, useLayoutEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { InfoIcon } from './Icons.tsx';

interface InfoTooltipProps {
  content: string;
  ariaLabel: string;
  title?: string;
  triggerText?: string;
  align?: 'left' | 'right' | 'center';
  darkSurface?: boolean;
}

export function InfoTooltip({
  content,
  ariaLabel,
  title,
  triggerText,
  align = 'left',
  darkSurface = false,
}: InfoTooltipProps) {
  const [hovered, setHovered] = useState(false);
  const [focused, setFocused] = useState(false);
  const [pinned, setPinned] = useState(false);
  const wrapRef = useRef<HTMLSpanElement | null>(null);
  const popoverRef = useRef<HTMLSpanElement | null>(null);
  const tipId = useId();

  const open = hovered || focused || pinned;

  useLayoutEffect(() => {
    if (!open) return;
    const clampToViewport = () => {
      const el = popoverRef.current;
      const wrap = wrapRef.current;
      if (!el || !wrap) return;
      const triggerRect = wrap.getBoundingClientRect();
      const vw = document.documentElement.clientWidth || window.innerWidth;
      const vh = document.documentElement.clientHeight || window.innerHeight;
      const pad = 12;

      el.style.position = 'fixed';
      el.style.right = 'auto';
      el.style.bottom = 'auto';
      el.style.transform = 'none';
      el.style.maxHeight = `${Math.max(120, vh - pad * 2)}px`;
      el.style.overflowY = 'auto';

      const popRect = el.getBoundingClientRect();
      const popW = popRect.width;
      const popH = popRect.height;

      let left = triggerRect.left;
      if (align === 'right') {
        left = triggerRect.right - popW;
      } else if (align === 'center') {
        left = triggerRect.left + triggerRect.width / 2 - popW / 2;
      }
      left = Math.max(pad, Math.min(vw - pad - popW, left));

      let top = triggerRect.bottom + 8;
      if (top + popH > vh - pad && triggerRect.top - popH - 8 >= pad) {
        top = triggerRect.top - popH - 8;
      }
      top = Math.max(pad, Math.min(vh - pad - popH, top));

      el.style.left = `${left}px`;
      el.style.top = `${top}px`;
    };
    clampToViewport();
    window.addEventListener('resize', clampToViewport);
    window.addEventListener('scroll', clampToViewport, true);
    return () => {
      window.removeEventListener('resize', clampToViewport);
      window.removeEventListener('scroll', clampToViewport, true);
    };
  }, [open, align]);

  useEffect(() => {
    if (!open) return;
    const handleOutside = (e: MouseEvent) => {
      const target = e.target as Node;
      if (
        wrapRef.current &&
        !wrapRef.current.contains(target) &&
        (!popoverRef.current || !popoverRef.current.contains(target))
      ) {
        setPinned(false);
        setHovered(false);
        setFocused(false);
      }
    };
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setPinned(false);
        setHovered(false);
        setFocused(false);
      }
    };
    document.addEventListener('mousedown', handleOutside);
    document.addEventListener('keydown', handleKey);
    return () => {
      document.removeEventListener('mousedown', handleOutside);
      document.removeEventListener('keydown', handleKey);
    };
  }, [open]);

  const triggerClass = [
    'info-trigger',
    triggerText ? 'info-trigger-with-text' : '',
    darkSurface ? 'info-trigger-dark' : '',
  ]
    .filter(Boolean)
    .join(' ');

  const popoverNode =
    open && typeof document !== 'undefined'
      ? createPortal(
          <span
            ref={popoverRef}
            id={tipId}
            className={`info-popover ${align}`}
            role="tooltip"
            onMouseEnter={() => setHovered(true)}
            onMouseLeave={() => setHovered(false)}
          >
            {title && <strong className="info-popover-title">{title}</strong>}
            {content}
          </span>,
          document.body,
        )
      : null;

  return (
    <span
      ref={wrapRef}
      className="info-popover-wrap"
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      onFocus={() => setFocused(true)}
      onBlur={(e) => {
        const next = e.relatedTarget as Node | null;
        if (!wrapRef.current?.contains(next) && !popoverRef.current?.contains(next)) {
          setFocused(false);
        }
      }}
    >
      <button
        type="button"
        className={triggerClass}
        aria-label={ariaLabel}
        aria-expanded={open}
        aria-describedby={open ? tipId : undefined}
        onClick={(e) => {
          e.stopPropagation();
          setPinned((v) => !v);
        }}
      >
        {triggerText && <span>{triggerText}</span>}
        <InfoIcon />
      </button>
      {popoverNode}
    </span>
  );
}
