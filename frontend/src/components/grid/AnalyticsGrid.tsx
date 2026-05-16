import { AgGridReact } from "ag-grid-react";
import {
  AllCommunityModule,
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
  return (
    <div className="ag-theme-quartz nps-grid" style={{ height }}>
      <AgGridReact<T>
        rowData={rows}
        columnDefs={columns}
        defaultColDef={{ sortable: true, resizable: true, filter: true }}
        suppressCellFocus
        enableCellTextSelection
        rowHeight={38}
        headerHeight={38}
        onRowClicked={(event) => event.data && onRowClick?.(event.data)}
      />
    </div>
  );
}
