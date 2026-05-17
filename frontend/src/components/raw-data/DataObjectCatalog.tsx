import type { DataObjectSummary } from "../../types/workbench";

type DataObjectCatalogProps = {
  objects: DataObjectSummary[];
  selectedKey: string;
  onSelect: (key: string) => void;
};

export function DataObjectCatalog({ objects, selectedKey, onSelect }: DataObjectCatalogProps) {
  const groups = groupBySchema(objects);
  return (
    <nav className="data-object-catalog" aria-label="数据库对象目录">
      {groups.map(([schemaGroup, items]) => (
        <section key={schemaGroup}>
          <p className="eyebrow">{schemaGroup}</p>
          {items.map((item) => (
            <button
              className={`data-object-button${item.key === selectedKey ? " is-active" : ""}`}
              key={item.key}
              type="button"
              onClick={() => onSelect(item.key)}
            >
              <strong>{item.title}</strong>
              <span>{item.mission}</span>
              <small>{item.grain}</small>
            </button>
          ))}
        </section>
      ))}
    </nav>
  );
}

function groupBySchema(objects: DataObjectSummary[]) {
  const groups = new Map<string, DataObjectSummary[]>();
  for (const item of objects) {
    groups.set(item.schema_group, [...(groups.get(item.schema_group) ?? []), item]);
  }
  return [...groups.entries()];
}
