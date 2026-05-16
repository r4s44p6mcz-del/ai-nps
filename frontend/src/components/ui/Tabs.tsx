import { useMemo, useRef } from "react";
import type { KeyboardEvent } from "react";

type TabItem = {
  key: string;
  label: string;
};

type TabsProps = {
  items: TabItem[];
  value: string;
  onChange: (value: string) => void;
  ariaLabel?: string;
  getPanelId?: (value: string) => string;
  idPrefix?: string;
};

export function Tabs({
  items,
  value,
  onChange,
  ariaLabel = "页面切换",
  getPanelId,
  idPrefix = "nps-tab",
}: TabsProps) {
  const buttonRefs = useRef<Array<HTMLButtonElement | null>>([]);
  const selectedIndex = useMemo(
    () => Math.max(0, items.findIndex((item) => item.key === value)),
    [items, value],
  );

  function selectByIndex(nextIndex: number) {
    const nextItem = items[nextIndex];
    if (!nextItem) return;

    onChange(nextItem.key);
    window.requestAnimationFrame(() => buttonRefs.current[nextIndex]?.focus());
  }

  function handleKeyDown(event: KeyboardEvent<HTMLButtonElement>) {
    if (!items.length) return;

    if (event.key === "ArrowRight" || event.key === "ArrowDown") {
      event.preventDefault();
      selectByIndex((selectedIndex + 1) % items.length);
    } else if (event.key === "ArrowLeft" || event.key === "ArrowUp") {
      event.preventDefault();
      selectByIndex((selectedIndex - 1 + items.length) % items.length);
    } else if (event.key === "Home") {
      event.preventDefault();
      selectByIndex(0);
    } else if (event.key === "End") {
      event.preventDefault();
      selectByIndex(items.length - 1);
    }
  }

  return (
    <div className="nps-tabs" role="tablist" aria-label={ariaLabel}>
      {items.map((item, index) => (
        <button
          key={item.key}
          ref={(element) => {
            buttonRefs.current[index] = element;
          }}
          id={`${idPrefix}-${item.key}`}
          className={`nps-tab ${item.key === value ? "nps-tab--active" : ""}`}
          type="button"
          role="tab"
          tabIndex={item.key === value ? 0 : -1}
          aria-selected={item.key === value}
          aria-controls={getPanelId?.(item.key)}
          onKeyDown={handleKeyDown}
          onClick={() => onChange(item.key)}
        >
          {item.label}
        </button>
      ))}
    </div>
  );
}
