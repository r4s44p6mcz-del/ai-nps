import { useEffect, useMemo, useState } from "react";
import {
  fetchAnalysisObjectDetail,
  fetchAnalysisObjects,
  fetchDataObjectDetail,
  fetchDataObjectRows,
  fetchDataObjects,
  fetchLlmHarnessTrace,
  fetchMonthDashboard,
  fetchMonths,
  fetchRelatedAnalysisObjects,
  fetchSurveyContext,
  previewSqlCopilot,
  runAnalysisObjectSemantic,
} from "./api";
import { BoardWorkbenchPage } from "./components/BoardWorkbenchPage";
import { HarnessDrawer } from "./components/HarnessDrawer";
import { MonthDashboardPage } from "./components/MonthDashboardPage";
import { RawDataBrowserPage } from "./components/RawDataBrowserPage";
import { SurveyContextDrawer } from "./components/SurveyContextDrawer";
import { Tabs } from "./components/ui/Tabs";
import type {
  AnalysisObjectDetailResponse,
  AnalysisObjectSummary,
  DataObjectDetail,
  DataObjectRowsPage,
  DataObjectSummary,
  HarnessTraceDetail,
  MonthDashboardResponse,
  MonthSummary,
  RelatedAnalysisObjectsResponse,
  SemanticRunRequest,
  SqlCopilotResponse,
  SurveyContextResponse,
} from "./types/workbench";
import "./styles.css";

type AppTab = "dashboard" | "workbench" | "raw";

const DATA_OBJECT_ROW_LIMIT = 100;
const DEFAULT_DATA_OBJECT_KEY = "quality_structure_gaps";

export default function App() {
  const [months, setMonths] = useState<MonthSummary[]>([]);
  const [selectedMonth, setSelectedMonth] = useState("");
  const [dashboard, setDashboard] = useState<MonthDashboardResponse | null>(null);
  const [objects, setObjects] = useState<AnalysisObjectSummary[]>([]);
  const [surveyContext, setSurveyContext] = useState<SurveyContextResponse | null>(null);
  const [dataObjects, setDataObjects] = useState<DataObjectSummary[]>([]);
  const [selectedDataObjectKey, setSelectedDataObjectKey] = useState(DEFAULT_DATA_OBJECT_KEY);
  const [dataObjectDetail, setDataObjectDetail] = useState<DataObjectDetail | null>(null);
  const [dataObjectRows, setDataObjectRows] = useState<DataObjectRowsPage | null>(null);
  const [dataObjectLoading, setDataObjectLoading] = useState(false);
  const [dataObjectError, setDataObjectError] = useState<string | null>(null);
  const [sqlCopilotResult, setSqlCopilotResult] = useState<SqlCopilotResponse | null>(null);
  const [sqlCopilotLoading, setSqlCopilotLoading] = useState(false);
  const [sqlCopilotError, setSqlCopilotError] = useState<string | null>(null);
  const [selectedBoardId, setSelectedBoardId] = useState<string | null>(null);
  const [relatedObjects, setRelatedObjects] = useState<RelatedAnalysisObjectsResponse | null>(null);
  const [relatedObjectsLoading, setRelatedObjectsLoading] = useState(false);
  const [relatedObjectsError, setRelatedObjectsError] = useState<string | null>(null);
  const [selectedDetailObjectId, setSelectedDetailObjectId] = useState<string | null>(null);
  const [analysisDetail, setAnalysisDetail] = useState<AnalysisObjectDetailResponse | null>(null);
  const [analysisDetailLoading, setAnalysisDetailLoading] = useState(false);
  const [analysisDetailError, setAnalysisDetailError] = useState<string | null>(null);
  const [harnessDrawerOpen, setHarnessDrawerOpen] = useState(false);
  const [harnessTrace, setHarnessTrace] = useState<HarnessTraceDetail | null>(null);
  const [harnessError, setHarnessError] = useState<string | null>(null);
  const [semanticRunning, setSemanticRunning] = useState(false);
  const [semanticRunError, setSemanticRunError] = useState<string | null>(null);
  const [semanticRunRequest, setSemanticRunRequest] = useState<SemanticRunRequest>({
    max_samples: 80,
    provider: null,
    dry_run: false,
  });
  const [tab, setTab] = useState<AppTab>("dashboard");
  const [surveyDrawerOpen, setSurveyDrawerOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [auxLoading, setAuxLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [auxError, setAuxError] = useState<string | null>(null);

  useEffect(() => {
    let ignore = false;

    setLoading(true);
    fetchMonths()
      .then((items) => {
        if (ignore) return;
        setMonths(items);
        setSelectedMonth((current) => current || items[0]?.period_key || "");
        setError(null);
      })
      .catch((requestError: unknown) => {
        if (ignore) return;
        setError(getErrorMessage(requestError, "月份列表加载失败"));
      })
      .finally(() => {
        if (!ignore) setLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, []);

  useEffect(() => {
    if (!selectedMonth) {
      setDashboard(null);
      setObjects([]);
      setSurveyContext(null);
      setDataObjects([]);
      setDataObjectDetail(null);
      setDataObjectRows(null);
      setSelectedBoardId(null);
      setRelatedObjects(null);
      setSelectedDetailObjectId(null);
      setAnalysisDetail(null);
      return;
    }

    let ignore = false;
    setLoading(true);
    setError(null);
    setSelectedBoardId(null);
    setRelatedObjects(null);
    setRelatedObjectsError(null);
    setSelectedDetailObjectId(null);
    setDashboard(null);
    setObjects([]);
    setDataObjectDetail(null);
    setDataObjectRows(null);
    setSqlCopilotResult(null);
    setSqlCopilotError(null);
    setAnalysisDetail(null);
    setAnalysisDetailError(null);
    setHarnessTrace(null);
    setHarnessError(null);
    setSemanticRunError(null);

    Promise.all([fetchMonthDashboard(selectedMonth), fetchAnalysisObjects(selectedMonth)])
      .then(([nextDashboard, nextObjects]) => {
        if (ignore) return;
        setDashboard(nextDashboard);
        setObjects(nextObjects);
      })
      .catch((requestError: unknown) => {
        if (ignore) return;
        setDashboard(null);
        setObjects([]);
        setSelectedBoardId(null);
        setSelectedDetailObjectId(null);
        setAnalysisDetail(null);
        setError(getErrorMessage(requestError, "月度分析数据加载失败"));
      })
      .finally(() => {
        if (!ignore) setLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, [selectedMonth]);

  useEffect(() => {
    if (!selectedMonth || !selectedBoardId) {
      setRelatedObjects(null);
      setRelatedObjectsLoading(false);
      setRelatedObjectsError(null);
      return;
    }

    let ignore = false;
    setRelatedObjectsLoading(true);
    setRelatedObjectsError(null);
    setRelatedObjects(null);

    fetchRelatedAnalysisObjects(selectedMonth, selectedBoardId)
      .then((payload) => {
        if (!ignore) setRelatedObjects(payload);
      })
      .catch((requestError: unknown) => {
        if (!ignore) {
          setRelatedObjectsError(getErrorMessage(requestError, "结构关系加载失败"));
        }
      })
      .finally(() => {
        if (!ignore) setRelatedObjectsLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, [selectedMonth, selectedBoardId]);

  useEffect(() => {
    if (!selectedMonth || !selectedDetailObjectId) {
      setAnalysisDetail(null);
      setAnalysisDetailLoading(false);
      setAnalysisDetailError(null);
      setSemanticRunError(null);
      return;
    }

    let ignore = false;
    setAnalysisDetailLoading(true);
    setAnalysisDetailError(null);
    setSemanticRunError(null);
    setAnalysisDetail(null);

    fetchAnalysisObjectDetail(selectedMonth, selectedDetailObjectId)
      .then((detail) => {
        if (ignore) return;
        setAnalysisDetail(detail);
      })
      .catch((requestError: unknown) => {
        if (ignore) return;
        setAnalysisDetailError(getErrorMessage(requestError, "分析对象详情加载失败"));
      })
      .finally(() => {
        if (!ignore) setAnalysisDetailLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, [selectedMonth, selectedDetailObjectId]);

  useEffect(() => {
    if (!selectedMonth) {
      setSurveyContext(null);
      setDataObjects([]);
      setAuxError(null);
      return;
    }

    let ignore = false;
    setAuxLoading(true);
    setAuxError(null);
    setSurveyContext(null);
    setDataObjects([]);

    Promise.allSettled([
      fetchSurveyContext(selectedMonth),
      fetchDataObjects(selectedMonth),
    ])
      .then(([surveyResult, objectResult]) => {
        if (ignore) return;

        if (surveyResult.status === "fulfilled") {
          setSurveyContext(surveyResult.value);
        }
        if (objectResult.status === "fulfilled") {
          setDataObjects(objectResult.value);
          if (!objectResult.value.some((item) => item.key === selectedDataObjectKey)) {
            setSelectedDataObjectKey(objectResult.value[0]?.key ?? DEFAULT_DATA_OBJECT_KEY);
          }
        }

        const failures = [surveyResult, objectResult].filter(
          (result) => result.status === "rejected",
        );
        if (failures.length) {
          setAuxError("问卷上下文或数据对象目录加载失败，主驾驶舱仍可继续使用。");
        }
      })
      .finally(() => {
        if (!ignore) setAuxLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, [selectedMonth, selectedDataObjectKey]);

  useEffect(() => {
    if (!selectedMonth || !selectedDataObjectKey) {
      setDataObjectDetail(null);
      setDataObjectRows(null);
      setDataObjectError(null);
      return;
    }

    let ignore = false;
    setDataObjectLoading(true);
    setDataObjectError(null);
    setDataObjectDetail(null);
    setDataObjectRows(null);

    Promise.all([
      fetchDataObjectDetail(selectedMonth, selectedDataObjectKey),
      fetchDataObjectRows(selectedMonth, selectedDataObjectKey, {
        limit: DATA_OBJECT_ROW_LIMIT,
        offset: 0,
      }),
    ])
      .then(([detail, rows]) => {
        if (ignore) return;
        setDataObjectDetail(detail);
        setDataObjectRows(rows);
      })
      .catch((requestError: unknown) => {
        if (!ignore) {
          setDataObjectError(getErrorMessage(requestError, "数据对象加载失败"));
        }
      })
      .finally(() => {
        if (!ignore) setDataObjectLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, [selectedMonth, selectedDataObjectKey]);

  const selectedBoard = useMemo(
    () =>
      objects.find(
        (item) => item.object_id === selectedBoardId && item.analysis_level === "board",
      ) ?? null,
    [objects, selectedBoardId],
  );

  function handleSelectBoard(board: AnalysisObjectSummary) {
    setSelectedBoardId(board.object_id);
    setRelatedObjects(null);
    setSelectedDetailObjectId(null);
    setAnalysisDetail(null);
    setTab("workbench");
  }

  function handleSelectObject(object: AnalysisObjectSummary) {
    if (object.analysis_level === "board") {
      setSelectedBoardId(object.object_id);
      setRelatedObjects(null);
      setSelectedDetailObjectId(null);
      setAnalysisDetail(null);
      return;
    }
    setSelectedDetailObjectId(object.object_id);
    setHarnessTrace(null);
    setHarnessError(null);
  }

  function refreshAnalysisDetail(objectId: string) {
    if (!selectedMonth) return Promise.resolve(null);
    setAnalysisDetailLoading(true);
    setAnalysisDetailError(null);
    return fetchAnalysisObjectDetail(selectedMonth, objectId)
      .then((detail) => {
        setAnalysisDetail(detail);
        return detail;
      })
      .catch((requestError: unknown) => {
        setAnalysisDetailError(getErrorMessage(requestError, "分析对象详情加载失败"));
        return null;
      })
      .finally(() => setAnalysisDetailLoading(false));
  }

  function handleOpenDetailHarness() {
    setHarnessDrawerOpen(true);
    setHarnessTrace(null);
    setHarnessError(null);

    const taskId = analysisDetail?.harness.llm_task_id;
    if (!taskId) return;

    fetchLlmHarnessTrace(taskId).then(setHarnessTrace).catch((requestError: unknown) => {
      setHarnessError(getErrorMessage(requestError, "Harness 追踪加载失败"));
    });
  }

  function handleSemanticRunRequestChange(patch: Partial<SemanticRunRequest>) {
    setSemanticRunRequest((current) => ({ ...current, ...patch }));
  }

  function handleRunSemantic() {
    if (!selectedMonth || !selectedDetailObjectId) return;
    const objectId = selectedDetailObjectId;
    setSemanticRunning(true);
    setSemanticRunError(null);
    setHarnessError(null);

    runAnalysisObjectSemantic(selectedMonth, objectId, {
      ...semanticRunRequest,
      provider: semanticRunRequest.provider || null,
      model_name: semanticRunRequest.model_name || null,
      max_samples: semanticRunRequest.max_samples ?? 80,
    })
      .then((result) =>
        refreshAnalysisDetail(objectId).then(() =>
          fetchLlmHarnessTrace(result.task_id).then((trace) => {
            setHarnessTrace(trace);
            setHarnessDrawerOpen(true);
          }),
        ),
      )
      .catch((requestError: unknown) => {
        setSemanticRunError(getErrorMessage(requestError, "语义分析运行失败"));
      })
      .finally(() => setSemanticRunning(false));
  }

  function handleSelectDataObject(key: string) {
    setSelectedDataObjectKey(key);
    setSqlCopilotResult(null);
    setSqlCopilotError(null);
  }

  function handlePreviewSql(prompt: string, scenarioKey?: string) {
    if (!selectedMonth || !selectedDataObjectKey) return;
    setSqlCopilotLoading(true);
    setSqlCopilotError(null);
    previewSqlCopilot(selectedMonth, {
      object_key: selectedDataObjectKey,
      user_prompt: prompt,
      scenario_key: scenarioKey ?? null,
    })
      .then(setSqlCopilotResult)
      .catch((requestError: unknown) => {
        setSqlCopilotError(getErrorMessage(requestError, "SQL 预览生成失败"));
      })
      .finally(() => setSqlCopilotLoading(false));
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <div>
          <p className="eyebrow">AI Native NPS</p>
          <h1>NPS 问卷管理与分析系统</h1>
        </div>
        <Tabs
          value={tab}
          onChange={(value) => setTab(value as AppTab)}
          ariaLabel="NPS 工作台页面"
          items={[
            { key: "dashboard", label: "月度驾驶舱" },
            { key: "workbench", label: "板块分析" },
            { key: "raw", label: "原始数据" },
          ]}
        />
        <div className="nps-header-actions" aria-label="透明上下文入口">
          <button
            className="nps-secondary-button"
            type="button"
            onClick={() => setSurveyDrawerOpen(true)}
          >
            问卷上下文
          </button>
        </div>
      </header>

      {error ? <div className="notice error app-notice">接口请求失败：{error}</div> : null}
      {auxError ? <div className="notice app-notice">{auxError}</div> : null}
      {harnessError ? <div className="notice error app-notice">{harnessError}</div> : null}
      {loading ? <div className="notice app-notice">正在加载月度分析数据...</div> : null}
      {auxLoading ? <div className="notice app-notice">正在加载问卷上下文与原始答案...</div> : null}

      {tab === "dashboard" ? (
        <MonthDashboardPage
          months={months}
          selectedMonth={selectedMonth}
          dashboard={dashboard}
          objects={objects}
          onMonthChange={setSelectedMonth}
          onSelectBoard={handleSelectBoard}
        />
      ) : null}

      {tab === "workbench" ? (
        <BoardWorkbenchPage
          selectedBoard={selectedBoard}
          objects={objects}
          dashboard={dashboard}
          detail={analysisDetail}
          month={selectedMonth}
          related={relatedObjects}
          relatedLoading={relatedObjectsLoading}
          relatedError={relatedObjectsError}
          detailLoading={analysisDetailLoading}
          detailError={analysisDetailError}
          semanticRunning={semanticRunning}
          semanticRunError={semanticRunError}
          semanticRunRequest={semanticRunRequest}
          onSelectObject={handleSelectObject}
          onSelectBoard={handleSelectBoard}
          onOpenRawData={() => setTab("raw")}
          onOpenHarness={handleOpenDetailHarness}
          onSemanticRunRequestChange={handleSemanticRunRequestChange}
          onRunSemantic={handleRunSemantic}
        />
      ) : null}

      {tab === "raw" ? (
        <RawDataBrowserPage
          month={selectedMonth}
          objects={dataObjects}
          selectedObjectKey={selectedDataObjectKey}
          detail={dataObjectDetail}
          rowsPage={dataObjectRows}
          detailLoading={dataObjectLoading}
          rowsLoading={dataObjectLoading}
          error={dataObjectError}
          sqlResult={sqlCopilotResult}
          sqlLoading={sqlCopilotLoading}
          sqlError={sqlCopilotError}
          onSelectObject={handleSelectDataObject}
          onPreviewSql={handlePreviewSql}
        />
      ) : null}

      <SurveyContextDrawer
        open={surveyDrawerOpen}
        onClose={() => setSurveyDrawerOpen(false)}
        context={surveyContext}
        month={selectedMonth}
      />

      <HarnessDrawer
        open={harnessDrawerOpen}
        onClose={() => setHarnessDrawerOpen(false)}
        trace={harnessTrace}
        bundle={analysisDetail?.answer_bundle ?? null}
      />
    </div>
  );
}

function getErrorMessage(error: unknown, fallback: string) {
  return error instanceof Error ? error.message : fallback;
}
