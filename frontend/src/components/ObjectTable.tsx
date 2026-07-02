import { useState } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";

interface ObjectTableProps {
  items: Array<{
    id: string;
    name: string;
    type: string;
    raw: Record<string, unknown>;
  }>;
  columns?: string[];
}

export default function ObjectTable({ items, columns }: ObjectTableProps) {
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const cols = columns || ["name", "type", "id"];

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-gray-700">
            <th className="w-8 p-2"></th>
            {cols.map((col) => (
              <th key={col} className="text-left p-2 text-gray-400 font-medium uppercase text-xs">
                {col}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {items.map((item) => (
            <>
              <tr
                key={item.id}
                className="border-b border-gray-800 hover:bg-gray-800/50 cursor-pointer"
                onClick={() => setExpandedId(expandedId === item.id ? null : item.id)}
              >
                <td className="p-2 text-gray-500">
                  {expandedId === item.id ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                </td>
                {cols.map((col) => (
                  <td key={col} className="p-2 font-mono text-xs">
                    {String((item as Record<string, unknown>)[col] || item.raw[col] || "")}
                  </td>
                ))}
              </tr>
              {expandedId === item.id && (
                <tr key={`${item.id}-detail`}>
                  <td colSpan={cols.length + 1} className="p-4 bg-gray-900">
                    <pre className="text-xs text-gray-300 overflow-auto max-h-64">
                      {JSON.stringify(item.raw, null, 2)}
                    </pre>
                  </td>
                </tr>
              )}
            </>
          ))}
          {items.length === 0 && (
            <tr>
              <td colSpan={cols.length + 1} className="p-4 text-center text-gray-500">
                No items
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
