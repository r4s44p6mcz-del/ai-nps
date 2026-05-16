import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  fetchAnswerBundle,
  fetchEvidenceSet,
  fetchHarnessInfo,
  fetchModules,
  fetchQuestions,
  fetchScopes,
  fetchSurveyTree,
} from "./api";
import { AnalysisToolRail } from "./components/AnalysisToolRail";
import { AnswerBundlePanel } from "./components/AnswerBundlePanel";
import { EvidenceSetPanel } from "./components/EvidenceSetPanel";
import { HarnessDrawer } from "./components/HarnessDrawer";
import { ModuleQuestionBrowser } from "./components/ModuleQuestionBrowser";
import { ScopeBar } from "./components/ScopeBar";
import { SurveyTreePanel } from "./components/SurveyTreePanel";
import { WorkbenchShell } from "./components/WorkbenchShell";

function StatusStrip({ loading, error }: { loading: boolean; error: Error | null }) {
  if (loading) return <div className="notice">正在加载工作台数据...</div>;
  if (error) return <div className="notice error">接口请求失败：{error.message}</div>;
  return null;
}

export default function App() {
  const [selectedScopeId, setSelectedScopeId] = useState<string>();
  const [selectedModule, setSelectedModule] = useState<string>();
  const [selectedQuestionId, setSelectedQuestionId] = useState<string>();
  const [selectedToolKey, setSelectedToolKey] = useState<string>();

  const scopes = useQuery({ queryKey: ["scopes"], queryFn: fetchScopes });
  const modules = useQuery({
    queryKey: ["modules", selectedScopeId],
    queryFn: () => fetchModules(selectedScopeId!),
    enabled: Boolean(selectedScopeId),
  });
  const questions = useQuery({
    queryKey: ["questions", selectedScopeId, selectedModule],
    queryFn: () => fetchQuestions(selectedScopeId!, selectedModule!),
    enabled: Boolean(selectedScopeId && selectedModule),
  });
  const surveyTree = useQuery({
    queryKey: ["survey-tree", selectedScopeId],
    queryFn: () => fetchSurveyTree(selectedScopeId!),
    enabled: Boolean(selectedScopeId),
  });
  const answerBundle = useQuery({
    queryKey: ["answer-bundle", selectedScopeId, selectedQuestionId],
    queryFn: () => fetchAnswerBundle(selectedScopeId!, selectedQuestionId!),
    enabled: Boolean(selectedScopeId && selectedQuestionId),
  });
  const evidenceSet = useQuery({
    queryKey: ["evidence-set", selectedScopeId],
    queryFn: () => fetchEvidenceSet(selectedScopeId!),
    enabled: Boolean(selectedScopeId),
  });
  const harness = useQuery({ queryKey: ["harness"], queryFn: fetchHarnessInfo });

  useEffect(() => {
    const firstScope = scopes.data?.[0]?.scope_id;
    if (firstScope && (!selectedScopeId || !scopes.data?.some((scope) => scope.scope_id === selectedScopeId))) {
      setSelectedScopeId(firstScope);
    }
  }, [scopes.data, selectedScopeId]);

  useEffect(() => {
    const firstModule = modules.data?.[0]?.module_key;
    if (firstModule && (!selectedModule || !modules.data?.some((module) => module.module_key === selectedModule))) {
      setSelectedModule(firstModule);
      setSelectedQuestionId(undefined);
    }
  }, [modules.data, selectedModule]);

  useEffect(() => {
    const firstQuestion = questions.data?.[0]?.question_id;
    if (
      firstQuestion &&
      (!selectedQuestionId || !questions.data?.some((question) => question.question_id === selectedQuestionId))
    ) {
      setSelectedQuestionId(firstQuestion);
    }
  }, [questions.data, selectedQuestionId]);

  useEffect(() => {
    const availableTool = answerBundle.data?.available_tools.find((tool) => tool.available);
    if (availableTool && !answerBundle.data?.available_tools.some((tool) => tool.tool_key === selectedToolKey)) {
      setSelectedToolKey(availableTool.tool_key);
    }
  }, [answerBundle.data, selectedToolKey]);

  const selectedTool = useMemo(
    () => answerBundle.data?.available_tools.find((tool) => tool.tool_key === selectedToolKey),
    [answerBundle.data, selectedToolKey],
  );

  const firstError =
    [scopes.error, modules.error, questions.error, surveyTree.error, answerBundle.error, evidenceSet.error, harness.error].find(
      Boolean,
    ) ?? null;
  const normalizedError = firstError instanceof Error ? firstError : null;
  const isLoading = scopes.isLoading || modules.isLoading || surveyTree.isLoading || harness.isLoading;

  function handleSelectScope(scopeId: string) {
    setSelectedScopeId(scopeId);
    setSelectedModule(undefined);
    setSelectedQuestionId(undefined);
    setSelectedToolKey(undefined);
  }

  function handleSelectModule(moduleKey: string) {
    setSelectedModule(moduleKey);
    setSelectedQuestionId(undefined);
    setSelectedToolKey(undefined);
  }

  function handleSelectQuestion(questionId: string) {
    const question = surveyTree.data?.nodes.find((node) => node.question_id === questionId);
    if (question?.module && question.module !== selectedModule) {
      setSelectedModule(question.module);
    }
    setSelectedQuestionId(questionId);
    setSelectedToolKey(undefined);
  }

  return (
    <WorkbenchShell>
      <ScopeBar scopes={scopes.data} selectedScopeId={selectedScopeId} onSelectScope={handleSelectScope} />
      <StatusStrip loading={isLoading} error={normalizedError} />

      <div className="workbenchGrid">
        <div className="primaryColumn">
          <ModuleQuestionBrowser
            modules={modules.data}
            questions={questions.data}
            selectedModule={selectedModule}
            selectedQuestionId={selectedQuestionId}
            loadingQuestions={questions.isFetching}
            onSelectModule={handleSelectModule}
            onSelectQuestion={handleSelectQuestion}
          />
          <SurveyTreePanel
            tree={surveyTree.data}
            selectedQuestionId={selectedQuestionId}
            onSelectQuestion={handleSelectQuestion}
          />
        </div>

        <div className="analysisColumn">
          <AnswerBundlePanel bundle={answerBundle.data} />
          <AnalysisToolRail
            tools={answerBundle.data?.available_tools}
            selectedToolKey={selectedToolKey}
            onSelectTool={setSelectedToolKey}
          />
          <HarnessDrawer info={harness.data} bundle={answerBundle.data} selectedTool={selectedTool} />
          <EvidenceSetPanel evidenceSet={evidenceSet.data} />
        </div>
      </div>
    </WorkbenchShell>
  );
}
