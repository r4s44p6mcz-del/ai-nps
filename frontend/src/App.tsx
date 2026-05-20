import { useEffect, useMemo, useRef, useState } from "react";
import type { ReactNode } from "react";
import {
  Activity,
  ChevronLeft,
  ChevronRight,
  CalendarDays,
  Circle,
  Columns3,
  Database,
  Download,
  Eye,
  Filter,
  FolderTree,
  Frown,
  GripVertical,
  LayoutDashboard,
  Maximize2,
  Meh,
  Minimize2,
  PanelLeftClose,
  PanelLeftOpen,
  PanelRightClose,
  PanelRightOpen,
  RotateCcw,
  Search,
  SmilePlus,
  Sparkles,
  Table2,
  Tags,
  TrendingUp,
} from "lucide-react";
import {
  fetchBusinessFilterOptions,
  fetchBusinessGroupFields,
  fetchBusinessGroupResponses,
  fetchBusinessGroups,
  fetchBusinessMonths,
  fetchBusinessNpsCatalog,
  fetchBusinessResponseTrace,
  type BusinessFieldSummary,
  type BusinessFilterKey,
  type BusinessFilterParams,
  type BusinessFilterSection,
  type BusinessGroupNpsSummary,
  type BusinessGroupResponseRow,
  type BusinessGroupSummary,
  type BusinessNpsCatalog,
  type BusinessNpsMetric,
  type BusinessMonthSummary,
  type BusinessResponseTrace,
} from "./api";
import "./styles.css";

type MainTab = "groups" | "fields" | "samples";
type InspectorTab = "months" | "filters" | "trace" | "lineage";
type SampleViewMode = "simple" | "full";
type NpsDeckTab = "overview" | "matrix";
type LineageScope = "all" | "local";

const FILTER_KEY_ORDER: BusinessFilterKey[] = [
  "vehicle_model",
  "region",
  "platform_type",
  "gender",
];

const GROUP_KIND_LABELS: Record<string, string> = {
  root: "整体",
  domain: "一级板块",
  business_domain: "一级板块",
  routing_domain: "路由板块",
  conditional_domain: "条件板块",
  diagnostic_domain: "诊断板块",
  product_attribute: "产品子域",
  product_attribute_basis: "判断依据",
  service_domain: "服务子域",
  question: "问题",
  orphan: "未归属",
};

const STATE_LABELS: Record<string, string> = {
  reached: "已触达",
  not_reached: "未触达",
  answered: "已回答",
  partial: "部分回答",
  empty: "空值",
  skipped: "跳过",
};

const ATTRIBUTE_LABELS: Record<string, string> = {
  submitted_at: "提交时间",
  submitted_month: "月份",
  platform_type: "平台",
  region: "区域",
  city: "城市",
  store: "门店",
  vehicle_model: "车型",
  gender: "性别",
  age: "年龄",
  answer_duration_seconds: "答题时长",
};

const FIELD_ROLE_LABELS: Record<string, string> = {
  nps: "NPS 评分",
  recommendation_reason_text: "推荐原因文本",
  recommendation_reason_enum_array: "推荐原因选项",
  improvement_opportunity_enum_array: "提升机会选项",
  subjective_feedback_text: "主观反馈",
  routing_single_enum: "路由题",
  resolution_status_single_enum: "解决状态",
  quality_issue_text: "实际质量问题",
  quality_concern_text: "质量担忧",
  judgment_basis_enum_array: "判断依据选项",
  dissatisfaction_feedback_text: "不满意反馈",
};

const ANSWER_TYPE_LABELS: Record<string, string> = {
  NPS_SCORE: "NPS 评分",
  ENUM_ARRAY: "多选",
  SINGLE_ENUM: "单选",
  TEXT: "文本",
  NUMBER: "数值",
  INTEGER: "整数",
};

const FIELD_COLLECTION_LABELS: Record<string, string> = {
  nps: "NPS",
  recommendation_reasons: "推荐原因",
  improvement_opportunities: "提升机会",
  subjective_feedbacks: "主观反馈",
  routing_questions: "路由问题",
  diagnostic_fields: "诊断字段",
  judgment_basis: "判断依据",
};

const numberFormatter = new Intl.NumberFormat("zh-CN");

export default function App() {
  const workspaceRef = useRef<HTMLElement | null>(null);
  const [leftCollapsed, setLeftCollapsed] = useState(false);
  const [rightCollapsed, setRightCollapsed] = useState(false);
  const [mainTab, setMainTab] = useState<MainTab>("groups");
  const [inspectorTab, setInspectorTab] = useState<InspectorTab>("months");
  const [months, setMonths] = useState<BusinessMonthSummary[]>([]);
  const [selectedMonth, setSelectedMonth] = useState("");
  const [filterOptions, setFilterOptions] = useState<BusinessFilterSection[]>([]);
  const [activeFilters, setActiveFilters] = useState<BusinessFilterParams>({});
  const [groups, setGroups] = useState<BusinessGroupSummary[]>([]);
  const [selectedGroupId, setSelectedGroupId] = useState<string | null>(null);
  const [fields, setFields] = useState<BusinessFieldSummary[]>([]);
  const [responses, setResponses] = useState<BusinessGroupResponseRow[]>([]);
  const [selectedDispatchId, setSelectedDispatchId] = useState<string | null>(null);
  const [sampleViewMode, setSampleViewMode] = useState<SampleViewMode>("simple");
  const [fieldColumnOrder, setFieldColumnOrder] = useState<string[]>([]);
  const [npsDeckTab, setNpsDeckTab] = useState<NpsDeckTab>("overview");
  const [lineageScope, setLineageScope] = useState<LineageScope>("all");
  const [npsCatalog, setNpsCatalog] = useState<BusinessNpsCatalog | null>(null);
  const [trace, setTrace] = useState<BusinessResponseTrace | null>(null);
  const [initialLoading, setInitialLoading] = useState(true);
  const [groupsLoading, setGroupsLoading] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);
  const [npsLoading, setNpsLoading] = useState(false);
  const [traceLoading, setTraceLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [traceError, setTraceError] = useState<string | null>(null);

  useEffect(() => {
    if ("scrollRestoration" in window.history) {
      window.history.scrollRestoration = "manual";
    }
    workspaceRef.current?.scrollTo({ top: 0, left: 0 });
  }, []);

  useEffect(() => {
    let ignore = false;
    setInitialLoading(true);
    fetchBusinessMonths()
      .then((items) => {
        if (ignore) return;
        setMonths(items);
        setSelectedMonth((current) => current || items[items.length - 1]?.period_key || "");
        setError(null);
      })
      .catch((requestError: unknown) => {
        if (!ignore) setError(getErrorMessage(requestError, "月份加载失败"));
      })
      .finally(() => {
        if (!ignore) setInitialLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, []);

  useEffect(() => {
    if (!selectedMonth) {
      setFilterOptions([]);
      setGroups([]);
      return;
    }

    let ignore = false;
    fetchBusinessFilterOptions({ month: selectedMonth })
      .then((sections) => {
        if (!ignore) setFilterOptions(orderFilterSections(sections));
      })
      .catch((requestError: unknown) => {
        if (!ignore) setError(getErrorMessage(requestError, "筛选项加载失败"));
      });

    return () => {
      ignore = true;
    };
  }, [selectedMonth]);

  useEffect(() => {
    if (!selectedMonth) return;

    let ignore = false;
    setGroupsLoading(true);
    setError(null);
    fetchBusinessGroups({ month: selectedMonth, ...activeFilters })
      .then((items) => {
        if (ignore) return;
        setGroups(items);
      })
      .catch((requestError: unknown) => {
        if (ignore) return;
        setGroups([]);
        setError(getErrorMessage(requestError, "Group 层级加载失败"));
      })
      .finally(() => {
        if (!ignore) setGroupsLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, [activeFilters, selectedMonth]);

  const groupsById = useMemo(
    () => new Map(groups.map((group) => [group.group_id, group])),
    [groups],
  );
  const rootGroup = useMemo(
    () => groups.find((group) => !group.parent_group_id) ?? groups[0] ?? null,
    [groups],
  );

  useEffect(() => {
    if (!groups.length) {
      setSelectedGroupId(null);
      return;
    }
    setSelectedGroupId((current) => {
      if (current && groups.some((group) => group.group_id === current)) return current;
      return rootGroup?.group_id ?? groups[0].group_id;
    });
  }, [groups, rootGroup]);

  const currentGroup = selectedGroupId
    ? groupsById.get(selectedGroupId) ?? rootGroup
    : rootGroup;
  const childGroups = useMemo(
    () =>
      currentGroup
        ? groups
            .filter((group) => group.parent_group_id === currentGroup.group_id)
            .sort((left, right) => left.ordinal - right.ordinal)
        : [],
    [currentGroup, groups],
  );
  const breadcrumb = useMemo(
    () => buildBreadcrumb(currentGroup, groupsById),
    [currentGroup, groupsById],
  );
  const lineageGroups = useMemo(() => orderGroupsAsTree(groups), [groups]);
  const parentGroup =
    currentGroup?.parent_group_id ? groupsById.get(currentGroup.parent_group_id) : null;
  const npsSummariesById = useMemo(
    () => new Map((npsCatalog?.groups ?? []).map((summary) => [summary.group_id, summary])),
    [npsCatalog],
  );
  const npsSummary = currentGroup ? npsSummariesById.get(currentGroup.group_id) ?? null : null;

  useEffect(() => {
    if (!currentGroup || !selectedMonth) {
      setFields([]);
      setResponses([]);
      setSelectedDispatchId(null);
      return;
    }

    let ignore = false;
    setDetailLoading(true);
    setDetailError(null);
    Promise.all([
      fetchBusinessGroupFields(currentGroup.group_id),
      fetchBusinessGroupResponses(currentGroup.group_id, {
        month: selectedMonth,
        includeAnswers: true,
        limit: 120,
        ...activeFilters,
      }),
    ])
      .then(([nextFields, nextResponses]) => {
        if (ignore) return;
        setFields(nextFields);
        setResponses(nextResponses);
        setSelectedDispatchId((current) => {
          if (current && nextResponses.some((item) => item.survey_dispatch_id === current)) {
            return current;
          }
          return nextResponses[0]?.survey_dispatch_id ?? null;
        });
      })
      .catch((requestError: unknown) => {
        if (ignore) return;
        setFields([]);
        setResponses([]);
        setSelectedDispatchId(null);
        setDetailError(getErrorMessage(requestError, "当前 Group 数据加载失败"));
      })
      .finally(() => {
        if (!ignore) setDetailLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, [activeFilters, currentGroup, selectedMonth]);

  useEffect(() => {
    setFieldColumnOrder((current) => {
      const fieldIds = fields.map((field) => field.field_id);
      const keptIds = current.filter((fieldId) => fieldIds.includes(fieldId));
      const addedIds = fieldIds.filter((fieldId) => !keptIds.includes(fieldId));
      return [...keptIds, ...addedIds];
    });
  }, [fields]);

  useEffect(() => {
    if (!selectedMonth) {
      setNpsCatalog(null);
      return;
    }

    let ignore = false;
    setNpsLoading(true);
    fetchBusinessNpsCatalog({
      month: selectedMonth,
      ...activeFilters,
    })
      .then((payload) => {
        if (!ignore) setNpsCatalog(payload);
      })
      .catch((requestError: unknown) => {
        if (!ignore) {
          setNpsCatalog(null);
          setDetailError(getErrorMessage(requestError, "NPS 聚合加载失败"));
        }
      })
      .finally(() => {
        if (!ignore) setNpsLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, [activeFilters, selectedMonth]);

  useEffect(() => {
    if (!selectedDispatchId) {
      setTrace(null);
      return;
    }

    let ignore = false;
    setTraceLoading(true);
    setTraceError(null);
    fetchBusinessResponseTrace(selectedDispatchId)
      .then((payload) => {
        if (!ignore) setTrace(payload);
      })
      .catch((requestError: unknown) => {
        if (!ignore) {
          setTrace(null);
          setTraceError(getErrorMessage(requestError, "样本 Trace 加载失败"));
        }
      })
      .finally(() => {
        if (!ignore) setTraceLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, [selectedDispatchId]);

  function selectMonth(periodKey: string) {
    setSelectedMonth(periodKey);
    setActiveFilters({});
    setSelectedDispatchId(null);
    setInspectorTab("months");
  }

  function toggleFilter(key: BusinessFilterKey, value: string) {
    setActiveFilters((current) => {
      const next = { ...current };
      if (next[key] === value) {
        delete next[key];
      } else {
        next[key] = value;
      }
      return next;
    });
    setSelectedDispatchId(null);
  }

  function openTrace(dispatchId: string) {
    setSelectedDispatchId(dispatchId);
    setInspectorTab("trace");
    setRightCollapsed(false);
  }

  function openMonths() {
    setInspectorTab("months");
    setRightCollapsed(false);
  }

  function openLocalGroupFilter() {
    setLineageScope("local");
    setInspectorTab("lineage");
    setRightCollapsed(false);
  }

  return (
    <div
      className={`npsShell ${leftCollapsed ? "leftCollapsed" : ""} ${
        rightCollapsed ? "rightCollapsed" : ""
      }`}
    >
      <aside className="leftRail">
        <div className="railBrand">
          <span className="brandMark">
            <Sparkles size={20} />
          </span>
          {!leftCollapsed ? <strong>NPS Admin</strong> : null}
          <button
            className="iconButton railToggle"
            aria-label={leftCollapsed ? "展开左侧栏" : "收起左侧栏"}
            onClick={() => setLeftCollapsed((current) => !current)}
            title={leftCollapsed ? "展开左侧栏" : "收起左侧栏"}
            type="button"
          >
            {leftCollapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
          </button>
        </div>

        <nav className="railNav" aria-label="Primary">
          <button className="navButton active" type="button">
            <Database size={20} />
            {!leftCollapsed ? <span>Data Explorer</span> : null}
          </button>
        </nav>
      </aside>

      <main className="workspace" ref={workspaceRef}>
        <header className="workspaceHeader">
          <div className="titleLockup">
            <span className="titleIcon">
              <LayoutDashboard size={34} />
            </span>
            <div>
              <h1>Data Explorer</h1>
              <p>Business Group Browser</p>
            </div>
          </div>
          <div className="headerActions">
            <button className="toolbarButton" onClick={openMonths} type="button">
              <CalendarDays size={18} />
              月度
              {selectedMonth ? <span>{selectedMonth}</span> : null}
            </button>
            <button className="toolbarButton" onClick={openLocalGroupFilter} type="button">
              <Search size={18} />
              Group
              <span>{childGroups.length}</span>
            </button>
            <button
              className="iconButton"
              aria-label={rightCollapsed ? "展开右侧栏" : "收起右侧栏"}
              onClick={() => setRightCollapsed((current) => !current)}
              title={rightCollapsed ? "展开右侧栏" : "收起右侧栏"}
              type="button"
            >
              {rightCollapsed ? <PanelRightOpen size={18} /> : <PanelRightClose size={18} />}
            </button>
          </div>
        </header>

        <TopGroupNavigator
          breadcrumb={breadcrumb}
          currentGroup={currentGroup}
          onSelectGroup={setSelectedGroupId}
          parentGroup={parentGroup}
        />

        <section className="controlDeck">
          <NpsTabbedDeck
            activeTab={npsDeckTab}
            currentGroup={currentGroup}
            loading={npsLoading || groupsLoading}
            onSelectGroup={(groupId) => setSelectedGroupId(groupId)}
            onTabChange={setNpsDeckTab}
            selectedMonth={selectedMonth}
            summary={npsSummary}
          />
          <ActiveFilterStrip
            activeFilters={activeFilters}
            filterOptions={filterOptions}
            onClear={() => setActiveFilters({})}
            onRemove={(key) =>
              setActiveFilters((current) => {
                const next = { ...current };
                delete next[key];
                return next;
              })
            }
          />
        </section>

        {error ? <div className="notice error">{error}</div> : null}
        {detailError ? <div className="notice error">{detailError}</div> : null}

        <section className="explorerCard">
          <div className="tabBar" role="tablist">
            <TabButton
              active={mainTab === "groups"}
              icon={<FolderTree size={17} />}
              label="子级 Group"
              onClick={() => setMainTab("groups")}
            />
            <TabButton
              active={mainTab === "fields"}
              icon={<Tags size={17} />}
              label="字段"
              onClick={() => setMainTab("fields")}
            />
            <TabButton
              active={mainTab === "samples"}
              icon={<Table2 size={17} />}
              label="样本"
              onClick={() => setMainTab("samples")}
            />
          </div>

          <div className="tabPanel">
            {mainTab === "groups" ? (
              <GroupTable
                childGroups={childGroups}
                emptyLabel={currentGroup ? `${currentGroup.name} 没有直属子级` : "无 Group 数据"}
                loading={initialLoading || groupsLoading}
                onSelect={(groupId) => setSelectedGroupId(groupId)}
              />
            ) : null}
            {mainTab === "fields" ? <FieldTable fields={fields} loading={detailLoading} /> : null}
            {mainTab === "samples" ? (
              <SampleTable
                columnOrder={fieldColumnOrder}
                exportName={`${selectedMonth || "month"}-${
                  currentGroup?.group_code ?? "group"
                }-samples.xls`}
                fields={fields}
                loading={detailLoading}
                mode={sampleViewMode}
                onColumnOrderChange={setFieldColumnOrder}
                onModeChange={setSampleViewMode}
                onOpenTrace={openTrace}
                responses={responses}
                selectedDispatchId={selectedDispatchId}
              />
            ) : null}
          </div>
        </section>
      </main>

      <aside className="rightInspector">
        <div className="inspectorCollapsed">
          <button
            className="iconButton"
            aria-label="展开右侧栏"
            onClick={() => setRightCollapsed(false)}
            title="展开右侧栏"
            type="button"
          >
            <PanelRightOpen size={18} />
          </button>
        </div>
        <div className="inspectorExpanded">
          <div className="inspectorHeader">
            <div>
              <span>INSPECTOR</span>
              <strong>{inspectorTitle(inspectorTab)}</strong>
            </div>
            <button
              className="iconButton"
              aria-label="收起右侧栏"
              onClick={() => setRightCollapsed(true)}
              title="收起右侧栏"
              type="button"
            >
              <PanelRightClose size={18} />
            </button>
          </div>

          <div className="inspectorTabs">
            <IconTab
              active={inspectorTab === "months"}
              icon={<CalendarDays size={16} />}
              label="月度"
              onClick={() => setInspectorTab("months")}
            />
            <IconTab
              active={inspectorTab === "filters"}
              icon={<Filter size={16} />}
              label="筛选"
              onClick={() => setInspectorTab("filters")}
            />
            <IconTab
              active={inspectorTab === "trace"}
              icon={<Eye size={16} />}
              label="Trace"
              onClick={() => setInspectorTab("trace")}
            />
            <IconTab
              active={inspectorTab === "lineage"}
              icon={<FolderTree size={16} />}
              label="层级"
              onClick={() => setInspectorTab("lineage")}
            />
          </div>

          <div className="inspectorBody">
            {inspectorTab === "months" ? (
              <MonthInspector
                months={months}
                onSelect={selectMonth}
                selectedMonth={selectedMonth}
              />
            ) : null}
            {inspectorTab === "filters" ? (
              <FilterInspector
                activeFilters={activeFilters}
                filterOptions={filterOptions}
                onClear={() => setActiveFilters({})}
                onClearSection={(key) =>
                  setActiveFilters((current) => {
                    const next = { ...current };
                    delete next[key];
                    return next;
                  })
                }
                onToggle={toggleFilter}
              />
            ) : null}
            {inspectorTab === "trace" ? (
              <TraceInspector
                error={traceError}
                loading={traceLoading}
                selectedDispatchId={selectedDispatchId}
                trace={trace}
              />
            ) : null}
            {inspectorTab === "lineage" ? (
              <LineageInspector
                currentGroup={currentGroup}
                groups={lineageGroups}
                onScopeChange={setLineageScope}
                onSelect={(groupId) => setSelectedGroupId(groupId)}
                scope={lineageScope}
              />
            ) : null}
          </div>
        </div>
      </aside>
    </div>
  );
}

function TopGroupNavigator({
  breadcrumb,
  currentGroup,
  parentGroup,
  onSelectGroup,
}: {
  breadcrumb: BusinessGroupSummary[];
  currentGroup: BusinessGroupSummary | null | undefined;
  parentGroup: BusinessGroupSummary | null | undefined;
  onSelectGroup: (groupId: string) => void;
}) {
  return (
    <section className="topGroupNavigator">
      <div className="topGroupMain">
        <div className="breadcrumbRow">
          {breadcrumb.map((group, index) => (
            <button
              className={index === breadcrumb.length - 1 ? "current" : ""}
              key={group.group_id}
              onClick={() => onSelectGroup(group.group_id)}
              type="button"
            >
              {index > 0 ? <ChevronRight size={15} /> : null}
              <span>{group.name}</span>
            </button>
          ))}
        </div>
        {currentGroup ? (
          <div className="topGroupMeta">
            <span>{kindLabel(currentGroup.group_kind)}</span>
            <strong>{currentGroup.group_code}</strong>
            <em>触达 {formatCount(currentGroup.reached_count)}</em>
            <em>回答 {formatCount(currentGroup.answered_count)}</em>
            <em>回答率 {answerRate(currentGroup)}%</em>
          </div>
        ) : null}
      </div>
      <button
        className="ghostButton"
        disabled={!parentGroup}
        onClick={() => parentGroup && onSelectGroup(parentGroup.group_id)}
        type="button"
      >
        <ChevronLeft size={17} />
        上一级
      </button>
    </section>
  );
}

function NpsTabbedDeck({
  activeTab,
  currentGroup,
  selectedMonth,
  summary,
  loading,
  onTabChange,
  onSelectGroup,
}: {
  activeTab: NpsDeckTab;
  currentGroup: BusinessGroupSummary | null | undefined;
  selectedMonth: string;
  summary: BusinessGroupNpsSummary | null;
  loading: boolean;
  onTabChange: (tab: NpsDeckTab) => void;
  onSelectGroup: (groupId: string) => void;
}) {
  const [expanded, setExpanded] = useState(false);

  function selectTab(tab: NpsDeckTab) {
    if (tab !== "matrix") {
      setExpanded(false);
    }
    onTabChange(tab);
  }

  return (
    <section
      className={`npsTabbedPanel ${
        activeTab === "matrix" ? "matrixActive" : "overviewActive"
      } ${expanded ? "expanded" : ""}`}
    >
      <div className="npsDeckHeader">
        <div>
          <strong>NPS 工作区</strong>
          <span>{currentGroup?.name ?? "未选择 Group"} · {selectedMonth || "未选择月份"}</span>
        </div>
        <div className="npsDeckActions">
          <div className="npsDeckTabs" role="tablist" aria-label="NPS 工作区视图">
            <button
              className={activeTab === "overview" ? "active" : ""}
              onClick={() => selectTab("overview")}
              type="button"
            >
              <Activity size={16} />
              NPS 概览
            </button>
            <button
              className={activeTab === "matrix" ? "active" : ""}
              onClick={() => selectTab("matrix")}
              type="button"
            >
              <FolderTree size={16} />
              子 Group 矩阵
            </button>
          </div>
          {activeTab === "matrix" ? (
            <div className="npsDeckTools">
              <button
                aria-label={expanded ? "收起子 Group 矩阵" : "展开子 Group 矩阵"}
                className="npsDeckIconButton"
                onClick={() => setExpanded((current) => !current)}
                title={expanded ? "收起矩阵" : "展开矩阵"}
                type="button"
              >
                {expanded ? <Minimize2 size={17} /> : <Maximize2 size={17} />}
              </button>
            </div>
          ) : null}
        </div>
      </div>
      <div className="npsDeckBody">
        {activeTab === "overview" ? (
          <NpsOverviewDeck
            currentGroup={currentGroup}
            loading={loading}
            selectedMonth={selectedMonth}
            summary={summary}
          />
        ) : (
          <ChildNpsMatrix
            loading={loading}
            onSelectGroup={onSelectGroup}
            selectedMonth={selectedMonth}
            summary={summary}
          />
        )}
      </div>
    </section>
  );
}

function NpsOverviewDeck({
  currentGroup,
  selectedMonth,
  summary,
  loading,
}: {
  currentGroup: BusinessGroupSummary | null | undefined;
  selectedMonth: string;
  summary: BusinessGroupNpsSummary | null;
  loading: boolean;
}) {
  const metric = summary?.current;
  return (
    <div className="npsOverviewDeck">
      <section className="npsHeroPanel">
        <div className="npsHeroHeader">
          <span className="npsHeroIcon">
            <Activity size={21} />
          </span>
          <div>
            <strong>{currentGroup?.name ?? "未选择 Group"}</strong>
            <em>{selectedMonth || "未选择月份"} · NPS</em>
          </div>
        </div>
        <div className="npsHeroBody">
          <div>
            <span className={`npsBigNumber ${npsTone(metric?.nps)}`}>
              {loading ? "..." : formatNps(metric?.nps)}
            </span>
            <small>
              样本 {formatCount(metric?.sample_count)} · 均分{" "}
              {metric?.mean_score === null || metric?.mean_score === undefined
                ? "-"
                : metric.mean_score.toFixed(2)}
            </small>
          </div>
          <div className="npsSegmentStack">
            <NpsSegmentStat
              icon={<SmilePlus size={16} />}
              label="推荐"
              rate={metric?.promoter_rate}
              value={metric?.promoter_count}
            />
            <NpsSegmentStat
              icon={<Meh size={16} />}
              label="中立"
              rate={metric?.passive_rate}
              value={metric?.passive_count}
            />
            <NpsSegmentStat
              icon={<Frown size={16} />}
              label="贬损"
              rate={metric?.detractor_rate}
              value={metric?.detractor_count}
            />
          </div>
        </div>
      </section>

      <section className="npsTrendPanel">
        <div className="npsPanelTitle">
          <TrendingUp size={18} />
          <div>
            <strong>跨月趋势</strong>
            <span>{summary?.name ?? currentGroup?.name ?? "当前 Group"}</span>
          </div>
        </div>
        <NpsTrendChart metrics={summary?.trend ?? []} selectedMonth={selectedMonth} />
      </section>
    </div>
  );
}

function NpsSegmentStat({
  icon,
  label,
  value,
  rate,
}: {
  icon: JSX.Element;
  label: string;
  value: number | null | undefined;
  rate: number | null | undefined;
}) {
  return (
    <div className="npsSegmentStat">
      <span>
        {icon}
        {label}
      </span>
      <strong>{formatCount(value)}</strong>
      <em>{formatPercent(rate)}</em>
    </div>
  );
}

function NpsTrendChart({
  metrics,
  selectedMonth,
}: {
  metrics: BusinessNpsMetric[];
  selectedMonth: string;
}) {
  const validMetrics = metrics.filter((metric) => metric.nps !== null && metric.sample_count > 0);
  if (!validMetrics.length) {
    return <div className="npsEmptyChart">暂无可计算 NPS 的月份</div>;
  }

  const width = 520;
  const height = 172;
  const paddingX = 28;
  const chartTop = 18;
  const chartHeight = 110;
  const xStep =
    validMetrics.length > 1 ? (width - paddingX * 2) / (validMetrics.length - 1) : 0;
  const points = validMetrics.map((metric, index) => {
    const nps = metric.nps ?? 0;
    const x = paddingX + index * xStep;
    const y = chartTop + ((100 - nps) / 200) * chartHeight;
    return { metric, x, y };
  });
  const polyline = points.map((point) => `${point.x},${point.y}`).join(" ");
  const zeroY = chartTop + chartHeight / 2;

  return (
    <div className="npsTrendChart">
      <svg aria-label="NPS 跨月趋势图" role="img" viewBox={`0 0 ${width} ${height}`}>
        <line className="trendGridLine" x1={paddingX} x2={width - paddingX} y1={chartTop} y2={chartTop} />
        <line className="trendZeroLine" x1={paddingX} x2={width - paddingX} y1={zeroY} y2={zeroY} />
        <line
          className="trendGridLine"
          x1={paddingX}
          x2={width - paddingX}
          y1={chartTop + chartHeight}
          y2={chartTop + chartHeight}
        />
        <polyline className="trendLine" points={polyline} />
        {points.map((point) => (
          <g key={point.metric.month}>
            <circle
              className={point.metric.month === selectedMonth ? "trendDot active" : "trendDot"}
              cx={point.x}
              cy={point.y}
              r={point.metric.month === selectedMonth ? 5.5 : 4}
            />
            <text className="trendValue" x={point.x} y={point.y - 9}>
              {formatNps(point.metric.nps)}
            </text>
            <text className="trendMonth" x={point.x} y={height - 14}>
              {point.metric.month.slice(2)}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}

function ChildNpsMatrix({
  summary,
  selectedMonth,
  loading,
  onSelectGroup,
}: {
  summary: BusinessGroupNpsSummary | null;
  selectedMonth: string;
  loading: boolean;
  onSelectGroup: (groupId: string) => void;
}) {
  const monthKeys = useMemo(
    () =>
      (summary?.trend ?? [])
        .map((metric) => metric.month)
        .filter(Boolean)
        .slice(-9)
        .reverse(),
    [summary],
  );

  return (
    <section className="childNpsPanel">
      <div className="npsPanelTitle">
        <FolderTree size={18} />
        <div>
          <strong>子 Group NPS</strong>
          <span>行是直属子 Group，列是月份；色带为推荐 / 中立 / 贬损分布</span>
        </div>
      </div>
      <div className="npsMatrixLegend" aria-label="NPS 人群分布图例">
        <span className="promoter">推荐</span>
        <span className="passive">中立</span>
        <span className="detractor">贬损</span>
      </div>
      <div className="npsMatrixShell">
        <table className="npsMatrixTable">
          <thead>
            <tr>
              <th>子 Group</th>
              {monthKeys.map((month) => (
                <th className={month === selectedMonth ? "currentMonth" : ""} key={month}>
                  {month}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {summary?.children.length ? (
              summary.children.map((child) => {
                const metricsByMonth = new Map(
                  child.months.map((metric) => [metric.month, metric]),
                );
                return (
                  <tr key={child.group_id}>
                    <td>
                      <button
                        className="npsChildButton"
                        onClick={() => onSelectGroup(child.group_id)}
                        type="button"
                      >
                        <strong>{child.name}</strong>
                        <small>{kindLabel(child.group_kind)}</small>
                      </button>
                    </td>
                    {monthKeys.map((month) => (
                      <td key={month}>
                        <NpsDistributionCell metric={metricsByMonth.get(month)} />
                      </td>
                    ))}
                  </tr>
                );
              })
            ) : (
              <tr>
                <td className="emptyCell" colSpan={Math.max(2, monthKeys.length + 1)}>
                  {loading ? "加载中" : "当前 Group 无直属子 Group 或无可计算 NPS"}
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function NpsDistributionCell({ metric }: { metric: BusinessNpsMetric | undefined }) {
  if (!metric || !metric.sample_count || metric.nps === null || metric.nps === undefined) {
    return <div className="npsMatrixCell empty">-</div>;
  }
  return (
    <div
      className={`npsMatrixCell ${npsTone(metric.nps)}`}
      title={`NPS ${formatNps(metric.nps)}；推荐 ${formatCount(
        metric.promoter_count,
      )}，中立 ${formatCount(metric.passive_count)}，贬损 ${formatCount(
        metric.detractor_count,
      )}`}
    >
      <div className="npsCellTop">
        <strong>{formatNps(metric.nps)}</strong>
        <em>n={formatCount(metric.sample_count)}</em>
      </div>
      <div className="npsDistributionRail">
        <span
          className="detractor"
          style={{ width: `${Math.max(metric.detractor_rate * 100, 2)}%` }}
        />
        <span
          className="passive"
          style={{ width: `${Math.max(metric.passive_rate * 100, 2)}%` }}
        />
        <span
          className="promoter"
          style={{ width: `${Math.max(metric.promoter_rate * 100, 2)}%` }}
        />
      </div>
    </div>
  );
}

function MonthInspector({
  months,
  selectedMonth,
  onSelect,
}: {
  months: BusinessMonthSummary[];
  selectedMonth: string;
  onSelect: (periodKey: string) => void;
}) {
  return (
    <div className="inspectorStack">
      <div className="monthOptionGrid">
        {[...months].reverse().map((month) => (
          <button
            className={`monthOptionCard ${selectedMonth === month.period_key ? "active" : ""}`}
            key={month.period_key}
            onClick={() => onSelect(month.period_key)}
            type="button"
          >
            <Circle size={15} />
            <span>{month.period_key}</span>
            <em>{formatCount(month.response_count)}</em>
          </button>
        ))}
      </div>
    </div>
  );
}

function ActiveFilterStrip({
  activeFilters,
  filterOptions,
  onRemove,
  onClear,
}: {
  activeFilters: BusinessFilterParams;
  filterOptions: BusinessFilterSection[];
  onRemove: (key: BusinessFilterKey) => void;
  onClear: () => void;
}) {
  const activeItems = FILTER_KEY_ORDER.flatMap((key) => {
    const value = activeFilters[key];
    if (!value) return [];
    const label = filterOptions.find((section) => section.key === key)?.label ?? key;
    return [{ key, label, value }];
  });
  if (!activeItems.length) return null;

  return (
    <div className="activeFilterStrip">
      {activeItems.map((item) => (
        <button
          className="activeFilterChip"
          key={item.key}
          onClick={() => onRemove(item.key)}
          type="button"
        >
          <Filter size={15} />
          <span>{item.label}</span>
          <strong>{item.value}</strong>
        </button>
      ))}
      <button className="clearFilterChip" onClick={onClear} type="button">
        <RotateCcw size={15} />
        清除
      </button>
    </div>
  );
}

function TabButton({
  active,
  icon,
  label,
  onClick,
}: {
  active: boolean;
  icon: JSX.Element;
  label: string;
  onClick: () => void;
}) {
  return (
    <button className={`tabButton ${active ? "active" : ""}`} onClick={onClick} type="button">
      {icon}
      <span>{label}</span>
    </button>
  );
}

function IconTab({
  active,
  icon,
  label,
  onClick,
}: {
  active: boolean;
  icon: JSX.Element;
  label: string;
  onClick: () => void;
}) {
  return (
    <button className={`inspectorTab ${active ? "active" : ""}`} onClick={onClick} type="button">
      {icon}
      <span>{label}</span>
    </button>
  );
}

function GroupTable({
  childGroups,
  emptyLabel,
  loading,
  onSelect,
}: {
  childGroups: BusinessGroupSummary[];
  emptyLabel: string;
  loading: boolean;
  onSelect: (groupId: string) => void;
}) {
  return (
    <div className="tableShell">
      <table>
        <thead>
          <tr>
            <th>Group</th>
            <th>类型</th>
            <th>业务域</th>
            <th className="numeric">触达</th>
            <th className="numeric">回答</th>
            <th className="numeric">回答率</th>
            <th className="actionCol" />
          </tr>
        </thead>
        <tbody>
          {childGroups.length ? (
            childGroups.map((group) => (
              <tr className="clickableTableRow" key={group.group_id} onClick={() => onSelect(group.group_id)}>
                <td>
                  <strong>{group.name}</strong>
                  <small>{group.group_code}</small>
                </td>
                <td>{kindLabel(group.group_kind)}</td>
                <td>{group.business_domain}</td>
                <td className="numeric">{formatCount(group.reached_count)}</td>
                <td className="numeric">{formatCount(group.answered_count)}</td>
                <td className="numeric">{answerRate(group)}%</td>
                <td className="actionCol">
                  <button
                    aria-label={`进入 ${group.name}`}
                    className="miniIconButton"
                    onClick={(event) => {
                      event.stopPropagation();
                      onSelect(group.group_id);
                    }}
                    title={`进入 ${group.name}`}
                    type="button"
                  >
                    <ChevronRight size={17} />
                  </button>
                </td>
              </tr>
            ))
          ) : (
            <tr>
              <td className="emptyCell" colSpan={7}>
                {loading ? "加载中" : emptyLabel}
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}

function FieldTable({
  fields,
  loading,
}: {
  fields: BusinessFieldSummary[];
  loading: boolean;
}) {
  return (
    <div className="tableShell">
      <table>
        <thead>
          <tr>
            <th>字段</th>
            <th>角色</th>
            <th>答案类型</th>
            <th>采集</th>
          </tr>
        </thead>
        <tbody>
          {fields.length ? (
            fields.map((field) => (
              <tr key={field.field_id}>
                <td>
                  <strong>{field.source_column_name}</strong>
                  <small title={field.field_code}>
                    {field.source_column_letter}列 · {fieldRoleLabel(field.field_role)}
                  </small>
                </td>
                <td title={field.field_role}>
                  <span className="metaPill">{fieldRoleLabel(field.field_role)}</span>
                </td>
                <td title={field.answer_type}>
                  <span className="metaPill neutral">{answerTypeLabel(field.answer_type)}</span>
                </td>
                <td title={field.field_collection}>{fieldCollectionLabel(field.field_collection)}</td>
              </tr>
            ))
          ) : (
            <tr>
              <td className="emptyCell" colSpan={4}>
                {loading ? "加载中" : "无直属字段"}
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}

function SampleTable({
  fields,
  responses,
  selectedDispatchId,
  loading,
  mode,
  columnOrder,
  exportName,
  onModeChange,
  onColumnOrderChange,
  onOpenTrace,
}: {
  fields: BusinessFieldSummary[];
  responses: BusinessGroupResponseRow[];
  selectedDispatchId: string | null;
  loading: boolean;
  mode: SampleViewMode;
  columnOrder: string[];
  exportName: string;
  onModeChange: (mode: SampleViewMode) => void;
  onColumnOrderChange: (fieldIds: string[]) => void;
  onOpenTrace: (dispatchId: string) => void;
}) {
  const [draggedFieldId, setDraggedFieldId] = useState<string | null>(null);
  const fieldsById = useMemo(
    () => new Map(fields.map((field) => [field.field_id, field])),
    [fields],
  );
  const orderedFields = useMemo(() => {
    const ordered = columnOrder.flatMap((fieldId) => {
      const field = fieldsById.get(fieldId);
      return field ? [field] : [];
    });
    const missing = fields.filter((field) => !columnOrder.includes(field.field_id));
    return [...ordered, ...missing];
  }, [columnOrder, fields, fieldsById]);

  function moveFieldColumn(targetFieldId: string) {
    if (!draggedFieldId || draggedFieldId === targetFieldId) {
      setDraggedFieldId(null);
      return;
    }
    const nextOrder = orderedFields.map((field) => field.field_id);
    const fromIndex = nextOrder.indexOf(draggedFieldId);
    const toIndex = nextOrder.indexOf(targetFieldId);
    if (fromIndex < 0 || toIndex < 0) {
      setDraggedFieldId(null);
      return;
    }
    const [moved] = nextOrder.splice(fromIndex, 1);
    nextOrder.splice(toIndex, 0, moved);
    onColumnOrderChange(nextOrder);
    setDraggedFieldId(null);
  }

  function downloadExcel() {
    downloadSampleExcel(orderedFields, responses, exportName);
  }

  return (
    <div className="samplePanel">
      <div className="sampleToolbar">
        <div className="sampleModeSwitch" aria-label="样本显示模式">
          <button
            className={mode === "simple" ? "active" : ""}
            onClick={() => onModeChange("simple")}
            type="button"
          >
            <Table2 size={16} />
            简洁
          </button>
          <button
            className={mode === "full" ? "active" : ""}
            onClick={() => onModeChange("full")}
            type="button"
          >
            <Columns3 size={16} />
            完整
          </button>
        </div>
        {mode === "full" ? (
          <button
            className="miniTextButton"
            disabled={!responses.length}
            onClick={downloadExcel}
            type="button"
          >
            <Download size={16} />
            Excel
          </button>
        ) : null}
      </div>

      <div className={`tableShell ${mode === "full" ? "wideTableShell" : ""}`}>
        <table className={mode === "full" ? "fullSampleTable" : ""}>
        <thead>
          <tr>
            <th>Dispatch ID</th>
            <th>月份</th>
            <th>触达状态</th>
            <th>回答状态</th>
            {mode === "full"
              ? orderedFields.map((field) => (
                  <th
                    className={`draggableColumn ${
                      draggedFieldId === field.field_id ? "dragging" : ""
                    }`}
                    draggable
                    key={field.field_id}
                    onDragEnd={() => setDraggedFieldId(null)}
                    onDragOver={(event) => event.preventDefault()}
                    onDragStart={() => setDraggedFieldId(field.field_id)}
                    onDrop={() => moveFieldColumn(field.field_id)}
                    title={`${field.source_column_name}\n${field.field_code}`}
                  >
                    <span className="draggableHeader">
                      <GripVertical size={14} />
                      <strong>{field.source_column_name}</strong>
                    </span>
                    <small>
                      {field.source_column_letter}列 · {answerTypeLabel(field.answer_type)}
                    </small>
                  </th>
                ))
              : null}
            <th className="actionCol" />
          </tr>
        </thead>
        <tbody>
          {responses.length ? (
            responses.map((row) => (
              <tr className={row.survey_dispatch_id === selectedDispatchId ? "selected" : ""} key={row.survey_dispatch_id}>
                <td>
                  <strong>{row.survey_dispatch_id}</strong>
                </td>
                <td>{row.submitted_month}</td>
                <td>{stateLabel(row.reach_state)}</td>
                <td>{stateLabel(row.answer_state)}</td>
                {mode === "full"
                  ? orderedFields.map((field) => (
                      <td className="sampleValueCell" key={field.field_id}>
                        {formatCellValue(row.field_values?.[field.field_id])}
                      </td>
                    ))
                  : null}
                <td className="actionCol">
                  <button
                    className="miniTextButton"
                    onClick={() => onOpenTrace(row.survey_dispatch_id)}
                    type="button"
                  >
                    <Eye size={16} />
                    Trace
                  </button>
                </td>
              </tr>
            ))
          ) : (
            <tr>
              <td className="emptyCell" colSpan={mode === "full" ? 5 + orderedFields.length : 5}>
                {loading ? "加载中" : "无匹配样本"}
              </td>
            </tr>
          )}
        </tbody>
        </table>
      </div>
    </div>
  );
}

function FilterInspector({
  filterOptions,
  activeFilters,
  onToggle,
  onClearSection,
  onClear,
}: {
  filterOptions: BusinessFilterSection[];
  activeFilters: BusinessFilterParams;
  onToggle: (key: BusinessFilterKey, value: string) => void;
  onClearSection: (key: BusinessFilterKey) => void;
  onClear: () => void;
}) {
  return (
    <div className="inspectorStack">
      <button className="wideActionButton" onClick={onClear} type="button">
        <RotateCcw size={17} />
        清除全部
      </button>
      {filterOptions.map((section) => (
        <div className="filterSection" key={section.key}>
          <div className="filterSectionHeader">
            <span>{section.label}</span>
            <button
              aria-label={`清除${section.label}筛选`}
              className="miniIconButton"
              onClick={() => onClearSection(section.key)}
              title={`清除${section.label}筛选`}
              type="button"
            >
              <RotateCcw size={15} />
            </button>
          </div>
          <div className="filterCards">
            {section.options.map((option) => (
              <button
                className={`filterOptionCard ${
                  activeFilters[section.key] === option.value ? "active" : ""
                }`}
                key={option.value}
                onClick={() => onToggle(section.key, option.value)}
                type="button"
              >
                <Tags size={16} />
                <span>{option.value}</span>
                <em>{formatCount(option.count)}</em>
              </button>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

function TraceInspector({
  selectedDispatchId,
  trace,
  loading,
  error,
}: {
  selectedDispatchId: string | null;
  trace: BusinessResponseTrace | null;
  loading: boolean;
  error: string | null;
}) {
  if (error) return <div className="notice error">{error}</div>;
  if (!selectedDispatchId) return <div className="emptyPanel">选择样本查看 Trace</div>;
  if (loading) return <div className="emptyPanel">加载中</div>;
  if (!trace) return <div className="emptyPanel">无 Trace</div>;

  return (
    <div className="traceStack">
      <div className="traceId">{trace.survey_dispatch_id}</div>
      <div className="attributeGrid">
        {Object.entries(ATTRIBUTE_LABELS).map(([key, label]) => (
          <div key={key}>
            <span>{label}</span>
            <strong>{formatValue(trace.attributes[key])}</strong>
          </div>
        ))}
      </div>
      <TraceBlock count={trace.group_states.length} title="Group States">
        {trace.group_states.slice(0, 12).map((state, index) => (
          <div className="traceRow" key={`${formatValue(state.group_id)}-${index}`}>
            <span>{formatValue(state.name)}</span>
            <em>
              {stateLabel(formatValue(state.reach_state))} /{" "}
              {stateLabel(formatValue(state.answer_state))}
            </em>
          </div>
        ))}
      </TraceBlock>
      <TraceBlock count={trace.answers.length} title="Answers">
        {trace.answers.slice(0, 16).map((answer, index) => (
          <div className="answerRow" key={`${formatValue(answer.answer_id)}-${index}`}>
            <span>{formatValue(answer.field_role)}</span>
            <strong>{answerValue(answer)}</strong>
          </div>
        ))}
      </TraceBlock>
    </div>
  );
}

function LineageInspector({
  currentGroup,
  groups,
  scope,
  onScopeChange,
  onSelect,
}: {
  currentGroup: BusinessGroupSummary | null | undefined;
  groups: BusinessGroupSummary[];
  scope: LineageScope;
  onScopeChange: (scope: LineageScope) => void;
  onSelect: (groupId: string) => void;
}) {
  const visibleGroups = useMemo(
    () => (scope === "local" ? localLineageGroups(currentGroup, groups) : groups),
    [currentGroup, groups, scope],
  );
  const minDepth = visibleGroups.length
    ? Math.min(...visibleGroups.map((group) => group.depth))
    : 0;

  return (
    <div className="lineageStack">
      <div className="lineageScopeSwitch" aria-label="Group 层级范围">
        <button
          className={scope === "local" ? "active" : ""}
          onClick={() => onScopeChange("local")}
          type="button"
        >
          <Search size={15} />
          当前层级
        </button>
        <button
          className={scope === "all" ? "active" : ""}
          onClick={() => onScopeChange("all")}
          type="button"
        >
          <FolderTree size={15} />
          全部
        </button>
      </div>
      <div className="lineageList">
        {visibleGroups.map((group) => (
          <button
            className={`lineageItem ${currentGroup?.group_id === group.group_id ? "active" : ""}`}
            key={group.group_id}
            onClick={() => onSelect(group.group_id)}
            style={{
              paddingLeft: `${
                scope === "local" ? 12 + (group.depth - minDepth) * 14 : 12 + group.depth * 14
              }px`,
            }}
            type="button"
          >
            <FolderTree size={16} />
            <span>{group.name}</span>
            <em>{formatCount(group.reached_count)}</em>
          </button>
        ))}
      </div>
    </div>
  );
}

function TraceBlock({
  title,
  count,
  children,
}: {
  title: string;
  count: number;
  children: ReactNode;
}) {
  return (
    <section className="traceBlock">
      <div>
        <h3>{title}</h3>
        <span>{count}</span>
      </div>
      {children}
    </section>
  );
}

function orderFilterSections(sections: BusinessFilterSection[]) {
  return [...sections].sort(
    (left, right) => FILTER_KEY_ORDER.indexOf(left.key) - FILTER_KEY_ORDER.indexOf(right.key),
  );
}

function buildBreadcrumb(
  group: BusinessGroupSummary | null | undefined,
  groupsById: Map<string, BusinessGroupSummary>,
) {
  const path: BusinessGroupSummary[] = [];
  let current = group;
  while (current) {
    path.unshift(current);
    current = current.parent_group_id ? groupsById.get(current.parent_group_id) : undefined;
  }
  return path;
}

function orderGroupsAsTree(groups: BusinessGroupSummary[]) {
  const groupsById = new Map(groups.map((group) => [group.group_id, group]));
  const childrenByParent = new Map<string | null, BusinessGroupSummary[]>();
  groups.forEach((group) => {
    const parentId =
      group.parent_group_id && groupsById.has(group.parent_group_id)
        ? group.parent_group_id
        : null;
    const children = childrenByParent.get(parentId) ?? [];
    children.push(group);
    childrenByParent.set(parentId, children);
  });
  childrenByParent.forEach((children) => {
    children.sort((left, right) => left.ordinal - right.ordinal || left.group_code.localeCompare(right.group_code));
  });

  const ordered: BusinessGroupSummary[] = [];
  const visited = new Set<string>();
  const visit = (group: BusinessGroupSummary) => {
    if (visited.has(group.group_id)) return;
    visited.add(group.group_id);
    ordered.push(group);
    (childrenByParent.get(group.group_id) ?? []).forEach(visit);
  };
  (childrenByParent.get(null) ?? []).forEach(visit);
  groups
    .slice()
    .sort((left, right) => left.depth - right.depth || left.ordinal - right.ordinal)
    .forEach(visit);
  return ordered;
}

function localLineageGroups(
  currentGroup: BusinessGroupSummary | null | undefined,
  groups: BusinessGroupSummary[],
) {
  if (!currentGroup) return groups.filter((group) => !group.parent_group_id);
  const currentParentId = currentGroup.parent_group_id ?? null;
  const sameLevel = groups.filter((group) => (group.parent_group_id ?? null) === currentParentId);
  const children = groups.filter((group) => group.parent_group_id === currentGroup.group_id);
  return [...sameLevel, ...children].sort(
    (left, right) =>
      left.depth - right.depth ||
      left.ordinal - right.ordinal ||
      left.group_code.localeCompare(right.group_code),
  );
}

function answerRate(group: BusinessGroupSummary) {
  if (!group.reached_count) return 0;
  return Math.round((group.answered_count / group.reached_count) * 100);
}

function kindLabel(kind: string) {
  return GROUP_KIND_LABELS[kind] ?? kind;
}

function fieldRoleLabel(role: string) {
  return FIELD_ROLE_LABELS[role] ?? role;
}

function answerTypeLabel(answerType: string) {
  return ANSWER_TYPE_LABELS[answerType] ?? answerType;
}

function fieldCollectionLabel(collection: string) {
  return FIELD_COLLECTION_LABELS[collection] ?? collection;
}

function stateLabel(state: string) {
  return STATE_LABELS[state] ?? state;
}

function inspectorTitle(tab: InspectorTab) {
  if (tab === "months") return "Months";
  if (tab === "filters") return "Filters";
  if (tab === "trace") return "Sample Trace";
  return "Group Lineage";
}

function downloadSampleExcel(
  fields: BusinessFieldSummary[],
  responses: BusinessGroupResponseRow[],
  exportName: string,
) {
  const headers = ["Dispatch ID", "月份", "触达状态", "回答状态", ...fields.map((field) => field.source_column_name)];
  const rows = responses.map((row) => [
    row.survey_dispatch_id,
    row.submitted_month,
    stateLabel(row.reach_state),
    stateLabel(row.answer_state),
    ...fields.map((field) => formatCellValue(row.field_values?.[field.field_id])),
  ]);
  const tableRows = [headers, ...rows]
    .map(
      (row) =>
        `<tr>${row
          .map((cell) => `<td style="mso-number-format:'\\@';">${escapeHtml(String(cell))}</td>`)
          .join("")}</tr>`,
    )
    .join("");
  const html = `<!doctype html><html><head><meta charset="utf-8" /></head><body><table>${tableRows}</table></body></html>`;
  const blob = new Blob([html], { type: "application/vnd.ms-excel;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = sanitizeFilename(exportName);
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

function sanitizeFilename(filename: string) {
  return filename.replace(/[\\/:*?"<>|]+/g, "-");
}

function escapeHtml(value: string) {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatCellValue(value: string | number | null | undefined) {
  if (value === null || value === undefined || value === "") return "-";
  if (typeof value === "number") return Number.isInteger(value) ? String(value) : String(value);
  return value;
}

function formatNps(value: number | null | undefined) {
  if (value === null || value === undefined) return "-";
  return value > 0 ? `+${value}` : String(value);
}

function formatPercent(value: number | null | undefined) {
  if (value === null || value === undefined) return "-";
  return `${Math.round(value * 100)}%`;
}

function npsTone(value: number | null | undefined) {
  if (value === null || value === undefined) return "neutral";
  if (value >= 40) return "positive";
  if (value < 0) return "negative";
  return "neutral";
}

function formatCount(value: number | null | undefined) {
  return numberFormatter.format(value ?? 0);
}

function formatValue(value: unknown): string {
  if (value === null || value === undefined || value === "") return "-";
  if (typeof value === "number") return numberFormatter.format(value);
  if (Array.isArray(value)) return value.map(formatValue).join(" / ");
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function answerValue(answer: Record<string, unknown>) {
  const choices = answer.choice_items;
  if (Array.isArray(choices) && choices.length) {
    return choices
      .map((choice) =>
        typeof choice === "object" && choice !== null
          ? formatValue((choice as Record<string, unknown>).display_label)
          : formatValue(choice),
      )
      .join("、");
  }
  return formatValue(
    answer.text_value ?? answer.normalized_value ?? answer.raw_value ?? answer.numeric_value,
  );
}

function getErrorMessage(error: unknown, fallback: string) {
  if (error instanceof Error && error.message) return error.message;
  return fallback;
}
