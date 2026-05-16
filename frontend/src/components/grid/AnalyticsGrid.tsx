import { AgGridReact } from "ag-grid-react";
import {
  AllCommunityModule,
  type CellKeyDownEvent,
  ModuleRegistry,
  type ColDef,
} from "ag-grid-community";
import "ag-grid-community/styles/ag-grid.css";
import "ag-grid-community/styles/ag-theme-quartz.css";

ModuleRegistry.registerModules([AllCommunityModule]);

type AnalyticsGridProps<T> = {
  rows: T[];
  columns: ColDef<T>[];
  height?: number;
  onRowClick?: (row: T) => void;
};

export function AnalyticsGrid<T extends object>({
  rows,
  columns,
  height = 420,
  onRowClick,
}: AnalyticsGridProps<T>) {
  function handleCellKeyDown(event: CellKeyDownEvent<T>) {
    const keyboardEvent = event.event;
    if (!(keyboardEvent instanceof KeyboardEvent)) return;
    if (!onRowClick || !event.data || !["Enter", " "].includes(keyboardEvent.key)) return;

    keyboardEvent.preventDefault();
    onRowClick(event.data);
  }

  return (
    <div className="ag-theme-quartz nps-grid" style={{ height }}>
      <AgGridReact<T>
        theme="legacy"
        rowData={rows}
        columnDefs={columns}
        defaultColDef={{ sortable: true, resizable: true, filter: true }}
        enableCellTextSelection
        rowHeight={38}
        headerHeight={38}
        onCellKeyDown={handleCellKeyDown}
        onRowClicked={(event) => event.data && onRowClick?.(event.data)}
      />
    </div>
  );
}
