import { useEffect, useMemo, useState } from "react";
import { fetchAnalysisObjects, fetchMonthDashboard, fetchMonths } from "./api";
import { BoardWorkbenchPage } from "./components/BoardWorkbenchPage";
import { MonthDashboardPage } from "./components/MonthDashboardPage";
import { Tabs } from "./components/ui/Tabs";
import type {
  AnalysisObjectSummary,
  MonthDashboardResponse,
  MonthSummary,
} from "./types/workbench";
import "./styles.css";

type AppTab = "dashboard" | "workbench";

export default function App() {
  const [months, setMonths] = useState<MonthSummary[]>([]);
  const [selectedMonth, setSelectedMonth] = useState("");
  const [dashboard, setDashboard] = useState<MonthDashboardResponse | null>(null);
  const [objects, setObjects] = useState<AnalysisObjectSummary[]>([]);
  const [selectedBoardId, setSelectedBoardId] = useState<string | null>(null);
  const [tab, setTab] = useState<AppTab>("dashboard");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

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
      return;
    }

    let ignore = false;
    setLoading(true);
    setError(null);

    Promise.all([fetchMonthDashboard(selectedMonth), fetchAnalysisObjects(selectedMonth)])
      .then(([nextDashboard, nextObjects]) => {
        if (ignore) return;
        setDashboard(nextDashboard);
        setObjects(nextObjects);
        setSelectedBoardId((current) =>
          current && nextObjects.some((item) => item.object_id === current) ? current : null,
        );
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
          ]}
        />
      </header>

      {error ? <div className="notice error app-notice">接口请求失败：{error}</div> : null}
      {loading ? <div className="notice app-notice">正在加载月度分析数据...</div> : null}

      {tab === "dashboard" ? (
        <MonthDashboardPage
          months={months}
          selectedMonth={selectedMonth}
          dashboard={dashboard}
          objects={objects}
          onMonthChange={setSelectedMonth}
          onSelectBoard={handleSelectBoard}
        />
      ) : (
        <BoardWorkbenchPage
          selectedBoard={selectedBoard}
          objects={objects}
          dashboard={dashboard}
          onSelectObject={handleSelectObject}
        />
      )}
    </div>
  );
}

function getErrorMessage(error: unknown, fallback: string) {
  return error instanceof Error ? error.message : fallback;
}
