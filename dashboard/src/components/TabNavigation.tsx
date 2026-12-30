import { useRef, type KeyboardEvent } from 'react';

const tabs = [
  { id: 'overview', label: 'Overview' },
  { id: 'route-lab', label: 'Route Lab' },
  { id: 'replay', label: 'Hong Kong replay' },
  { id: 'integrity', label: 'Integrity' },
  { id: 'data-contract', label: 'Data Contract' },
] as const;

export type TabId = (typeof tabs)[number]['id'];

interface TabNavigationProps {
  activeTab: TabId;
  onChange: (tab: TabId) => void;
}

export function TabNavigation({ activeTab, onChange }: TabNavigationProps) {
  const buttonRefs = useRef<Array<HTMLButtonElement | null>>([]);

  function handleKeyDown(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    let nextIndex: number | null = null;
    if (event.key === 'ArrowRight') {
      nextIndex = (index + 1) % tabs.length;
    } else if (event.key === 'ArrowLeft') {
      nextIndex = (index - 1 + tabs.length) % tabs.length;
    } else if (event.key === 'Home') {
      nextIndex = 0;
    } else if (event.key === 'End') {
      nextIndex = tabs.length - 1;
    }

    if (nextIndex !== null) {
      event.preventDefault();
      onChange(tabs[nextIndex].id);
      buttonRefs.current[nextIndex]?.focus();
    }
  }

  return (
    <nav className="tab-navigation" aria-label="Dashboard sections">
      <div className="tab-list" role="tablist" aria-label="Dashboard sections">
        {tabs.map((tab, index) => (
          <button
            key={tab.id}
            ref={(element) => {
              buttonRefs.current[index] = element;
            }}
            id={`tab-${tab.id}`}
            type="button"
            role="tab"
            aria-selected={activeTab === tab.id}
            aria-controls={`panel-${tab.id}`}
            tabIndex={activeTab === tab.id ? 0 : -1}
            className="tab-button"
            onClick={() => onChange(tab.id)}
            onKeyDown={(event) => handleKeyDown(event, index)}
          >
            <span className="tab-index" aria-hidden="true">
              0{index + 1}
            </span>
            {tab.label}
          </button>
        ))}
      </div>
    </nav>
  );
}
