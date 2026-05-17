import type { DataObjectDetail } from "../../types/workbench";

type DataObjectDetailPanelProps = {
  detail: DataObjectDetail | null;
  loading: boolean;
  error: string | null;
};

export function DataObjectDetailPanel({ detail, loading, error }: DataObjectDetailPanelProps) {
  if (loading) {
    return (
      <section className="data-object-detail">
        <p className="eyebrow">Object Contract</p>
        <h2>正在加载对象说明</h2>
      </section>
    );
  }

  if (error) {
    return (
      <section className="data-object-detail">
        <p className="eyebrow">Object Contract</p>
        <h2>对象说明加载失败</h2>
        <p>{error}</p>
      </section>
    );
  }

  if (!detail) {
    return (
      <section className="data-object-detail">
        <p className="eyebrow">Object Contract</p>
        <h2>请选择数据库对象</h2>
      </section>
    );
  }

  return (
    <section className="data-object-detail">
      <p className="eyebrow">Object Contract</p>
      <h2>{detail.title}</h2>
      <p>{detail.mission}</p>
      <dl>
        <div>
          <dt>粒度</dt>
          <dd>{detail.grain}</dd>
        </div>
        <div>
          <dt>逻辑</dt>
          <dd>{detail.logic}</dd>
        </div>
        <div>
          <dt>来源</dt>
          <dd>{detail.source_tables.join(" / ")}</dd>
        </div>
      </dl>

      {detail.warnings.length ? (
        <div className="data-object-warnings">
          {detail.warnings.map((warning) => (
            <span key={warning}>{warning}</span>
          ))}
        </div>
      ) : null}

      <table className="field-dictionary">
        <thead>
          <tr>
            <th>字段</th>
            <th>含义</th>
            <th>来源</th>
          </tr>
        </thead>
        <tbody>
          {detail.fields.map((field) => (
            <tr key={field.name}>
              <td>
                <strong>{field.name}</strong>
                <small>{field.type}</small>
              </td>
              <td>{field.description}</td>
              <td>{field.source}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
