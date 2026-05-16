import { useEffect, useMemo, useState } from "react";
import {
  fetchAnalysisObjects,
  fetchMonthDashboard,
  fetchMonths,
  fetchRawAnswers,
  fetchSurveyContext,
} from "./api";
import { BoardWorkbenchPage } from "./components/BoardWorkbenchPage";
import { HarnessDrawer } from "./components/HarnessDrawer";
import { MonthDashboardPage } from "./components/MonthDashboardPage";
import { RawDataBrowserPage } from "./components/RawDataBrowserPage";
import { SurveyContextDrawer } from "./components/SurveyContextDrawer";
import { Tabs } from "./components/ui/Tabs";
import type {
  AnalysisObjectSummary,
  MonthDashboardResponse,
  MonthSummary,
  RawAnswerPage,
  SurveyContextResponse,
} from "./types/workbench";
import "./styles.css";

type AppTab = "dashboard" | "workbench" | "raw";

const RAW_SAMPLE_LIMIT = 25;

export default function App() {
  const [months, setMonths] = useState<MonthSummary[]>([]);
  const [selectedMonth, setSelectedMonth] = useState("");
  const [dashboard, setDashboard] = useState<MonthDashboardResponse | null>(null);
  const [objects, setObjects] = useState<AnalysisObjectSummary[]>([]);
  const [surveyContext, setSurveyContext] = useState<SurveyContextResponse | null>(null);
  const [rawAnswers, setRawAnswers] = useState<RawAnswerPage | null>(null);
  const [selectedBoardId, setSelectedBoardId] = useState<string | null>(null);
  const [tab, setTab] = useState<AppTab>("dashboard");
  const [surveyDrawerOpen, setSurveyDrawerOpen] = useState(false);
  const [harnessDrawerOpen, setHarnessDrawerOpen] = useState(false);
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
      setRawAnswers(null);
      setSelectedBoardId(null);
      return;
    }

    let ignore = false;
    setLoading(true);
    setError(null);
    setSelectedBoardId(null);
    setDashboard(null);
    setObjects([]);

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
    if (!selectedMonth) {
      setSurveyContext(null);
      setRawAnswers(null);
      setAuxError(null);
      return;
    }

    let ignore = false;
    setAuxLoading(true);
    setAuxError(null);
    setSurveyContext(null);
    setRawAnswers(null);

    Promise.allSettled([
      fetchSurveyContext(selectedMonth),
      fetchRawAnswers(selectedMonth, { limit: RAW_SAMPLE_LIMIT, offset: 0 }),
    ])
      .then(([surveyResult, rawResult]) => {
        if (ignore) return;

        if (surveyResult.status === "fulfilled") {
          setSurveyContext(surveyResult.value);
        }
        if (rawResult.status === "fulfilled") {
          setRawAnswers(rawResult.value);
        }

        const failures = [surveyResult, rawResult].filter(
          (result) => result.status === "rejected",
        );
        if (failures.length) {
          setAuxError("问卷上下文或原始答案加载失败，主驾驶舱仍可继续使用。");
        }
      })
      .finally(() => {
        if (!ignore) setAuxLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, [selectedMonth]);

  const selectedBoard = useMemo(
    () =>
      objects.find(
        (item) => item.object_id === selectedBoardId && item.analysis_level === "board",
      ) ?? null,
    [objects, selectedBoardId],
  );

  function handleSelectBoard(board: AnalysisObjectSummary) {
    setSelectedBoardId(board.object_id);
    setTab("workbench");
  }

  function handleSelectObject(object: AnalysisObjectSummary) {
    if (object.analysis_level === "board") {
      setSelectedBoardId(object.object_id);
    }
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
          <button
            className="nps-secondary-button"
            type="button"
            onClick={() => setHarnessDrawerOpen(true)}
          >
            Harness
          </button>
        </div>
      </header>

      {error ? <div className="notice error app-notice">接口请求失败：{error}</div> : null}
      {auxError ? <div className="notice app-notice">{auxError}</div> : null}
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
          onSelectObject={handleSelectObject}
        />
      ) : null}

      {tab === "raw" ? <RawDataBrowserPage month={selectedMonth} page={rawAnswers} /> : null}

      <SurveyContextDrawer
        open={surveyDrawerOpen}
        onClose={() => setSurveyDrawerOpen(false)}
        context={surveyContext}
        month={selectedMonth}
      />
      <HarnessDrawer open={harnessDrawerOpen} onClose={() => setHarnessDrawerOpen(false)} />
    </div>
  );
}

function getErrorMessage(error: unknown, fallback: string) {
  return error instanceof Error ? error.message : fallback;
}
