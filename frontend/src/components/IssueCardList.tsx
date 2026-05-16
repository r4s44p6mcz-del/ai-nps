import type { IssueCard } from "../api";

export function IssueCardList({ card }: { card?: IssueCard }) {
  return (
    <section className="panel" id="issue-card">
      <div className="panelHeader">
        <h2>问题卡片</h2>
        <span>{card?.["所属模块"] ?? "产品体验"}</span>
      </div>
      {card ? (
        <>
          <h3>{card.title}</h3>
          <p className="leadText">{card["问题定义"]}</p>
          <dl className="detailList">
            <dt>影响人群</dt>
            <dd>{card["影响人群"] ?? "-"}</dd>
            <dt>影响范围</dt>
            <dd>{card["影响范围"] ?? "-"}</dd>
            <dt>可能机制</dt>
            <dd>{card["可能机制"] ?? "-"}</dd>
            <dt>风险/置信度</dt>
            <dd>{card["风险/置信度"] ?? "-"}</dd>
          </dl>
          <h4>建议动作</h4>
          <ul className="actionList">
            {(card["建议动作"] ?? []).map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </>
      ) : (
        <p className="emptyText">暂无问题卡片数据</p>
      )}
    </section>
  );
}
