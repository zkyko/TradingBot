interface Column<T> {
  key: keyof T | string;
  label: string;
  align?: "left" | "right" | "center";
  render?: (row: T) => React.ReactNode;
}

interface DataTableProps<T> {
  columns: Column<T>[];
  rows: T[];
  keyField: keyof T;
  emptyText?: string;
}

export function DataTable<T>({ columns, rows, keyField, emptyText = "No data" }: DataTableProps<T>) {
  if (rows.length === 0) {
    return (
      <div className="text-zinc-500 text-sm py-10 text-center bg-zinc-900/40 border border-zinc-800 rounded-lg">
        {emptyText}
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-zinc-800">
      <table className="w-full text-sm">
        <thead>
          <tr className="bg-zinc-900 border-b border-zinc-800">
            {columns.map((col) => (
              <th
                key={String(col.key)}
                className={`px-4 py-3 text-zinc-400 font-medium text-${col.align ?? "left"}`}
              >
                {col.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-zinc-800">
          {rows.map((row) => (
            <tr key={String(row[keyField])} className="hover:bg-zinc-900/50">
              {columns.map((col) => (
                <td
                  key={String(col.key)}
                  className={`px-4 py-3 text-${col.align ?? "left"} text-zinc-300`}
                >
                  {col.render ? col.render(row) : String((row as Record<string, unknown>)[String(col.key)] ?? "")}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
