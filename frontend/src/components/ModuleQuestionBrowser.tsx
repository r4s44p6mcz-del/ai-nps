import type { ModuleSummary, QuestionSummary } from "../types/workbench";

type ModuleQuestionBrowserProps = {
  modules?: ModuleSummary[];
  questions?: QuestionSummary[];
  selectedModule?: string;
  selectedQuestionId?: string;
  loadingQuestions?: boolean;
  onSelectModule: (moduleKey: string) => void;
  onSelectQuestion: (questionId: string) => void;
};

function QuestionBadges({ question }: { question: QuestionSummary }) {
  return (
    <div className="questionBadges" aria-label="问题数据形态">
      {question.has_score ? <span>评分</span> : null}
      {question.has_choice ? <span>选项</span> : null}
      {question.has_text ? <span>主观答文本</span> : null}
      {!question.has_score && !question.has_choice && !question.has_text ? <span>原始字段</span> : null}
    </div>
  );
}

export function ModuleQuestionBrowser({
  modules = [],
  questions = [],
  selectedModule,
  selectedQuestionId,
  loadingQuestions = false,
  onSelectModule,
  onSelectQuestion,
}: ModuleQuestionBrowserProps) {
  return (
    <section className="panel moduleBrowser" id="module-question-browser">
      <div className="panelHeader">
        <div>
          <p className="eyebrow">分析主线</p>
          <h2>月份 → 模块 → 问题</h2>
        </div>
        <span>{modules.length} 个模块</span>
      </div>

      <div className="moduleTabs" role="tablist" aria-label="问卷模块">
        {modules.map((module) => (
          <button
            type="button"
            key={module.module_key}
            className={module.module_key === selectedModule ? "isActive" : ""}
            onClick={() => onSelectModule(module.module_key)}
          >
            <span>{module.display_name}</span>
            <strong>{module.question_count}</strong>
          </button>
        ))}
      </div>

      <div className="questionList" aria-live="polite">
        {loadingQuestions ? <p className="emptyText">正在加载问题节点...</p> : null}
        {!loadingQuestions && questions.length === 0 ? (
          <p className="emptyText">当前模块还没有可分析问题。</p>
        ) : null}
        {questions.map((question) => (
          <button
            type="button"
            key={question.question_id}
            className={question.question_id === selectedQuestionId ? "questionRow isActive" : "questionRow"}
            onClick={() => onSelectQuestion(question.question_id)}
          >
            <span className="questionMain">
              <strong>{question.display_name}</strong>
              <small>{question.source_column}</small>
              <QuestionBadges question={question} />
            </span>
            <span className="questionReach">
              <strong>{question.answered_count}</strong>
              <small>回答 / 触达 {question.reached_count}</small>
            </span>
          </button>
        ))}
      </div>
    </section>
  );
}
