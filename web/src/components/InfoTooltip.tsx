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
  const triggerRef = useRef<HTMLButtonElement | null>(null);
  const popoverRef = useRef<HTMLSpanElement | null>(null);
  const tipId = useId();

  const open = hovered || focused || pinned;

  useEffect(() => {
    const onOtherOpen = (e: Event) => {
      const id = (e as CustomEvent<string>).detail;
      if (id !== tipId) {
        setPinned(false);
        setHovered(false);
        setFocused(false);
      }
    };
    window.addEventListener('info-tooltip-open', onOtherOpen);
    return () => window.removeEventListener('info-tooltip-open', onOtherOpen);
  }, [tipId]);

  useEffect(() => {
    if (open) {
      window.dispatchEvent(new CustomEvent('info-tooltip-open', { detail: tipId }));
    }
  }, [open, tipId]);

  useLayoutEffect(() => {
    if (!open) return;
    const clampToViewport = () => {
      const el = popoverRef.current;
      const trigger = triggerRef.current ?? wrapRef.current;
      if (!el || !trigger) return;
      const triggerRect = trigger.getBoundingClientRect();
      const vw = Math.min(window.innerWidth, document.documentElement.clientWidth || window.innerWidth);
      const vh = Math.min(window.innerHeight, document.documentElement.clientHeight || window.innerHeight);
      const pad = 10;
      const gap = 8;

      el.style.position = 'fixed';
      el.style.right = 'auto';
      el.style.bottom = 'auto';
      el.style.transform = 'none';
      el.style.left = '0px';
      el.style.top = '0px';
      el.style.maxWidth = `min(300px, ${Math.max(180, vw - pad * 2)}px)`;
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

      let top = triggerRect.bottom + gap;
      if (top + popH > vh - pad && triggerRect.top - popH - gap >= pad) {
        top = triggerRect.top - popH - gap;
      }
      top = Math.max(pad, Math.min(vh - pad - popH, top));

      el.style.left = `${Math.round(left)}px`;
      el.style.top = `${Math.round(top)}px`;
    };
    clampToViewport();
    window.addEventListener('resize', clampToViewport);
    window.addEventListener('scroll', clampToViewport, { passive: true, capture: true });
    return () => {
      window.removeEventListener('resize', clampToViewport);
      window.removeEventListener('scroll', clampToViewport, { capture: true });
    };
  }, [open, align, content, title]);

  useEffect(() => {
    if (!open) return;
    const handleOutside = (e: Event) => {
      const target = e.target as Node | null;
      if (
        target &&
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
    document.addEventListener('touchstart', handleOutside, { passive: true });
    document.addEventListener('keydown', handleKey);
    return () => {
      document.removeEventListener('mousedown', handleOutside);
      document.removeEventListener('touchstart', handleOutside);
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
        ref={triggerRef}
        type="button"
        className={triggerClass}
        aria-label={ariaLabel}
        aria-expanded={open}
        aria-describedby={open ? tipId : undefined}
        onClick={(e) => {
          e.stopPropagation();
          if (pinned) {
            setPinned(false);
            setHovered(false);
            setFocused(false);
          } else {
            setPinned(true);
          }
        }}
      >
        {triggerText && <span>{triggerText}</span>}
        <InfoIcon />
      </button>
      {popoverNode}
    </span>
  );
}
