import StatusBadge from "./StatusBadge";
import type { DiffItem } from "../types";

interface DiffViewerProps {
  items: DiffItem[];
}

export default function DiffViewer({ items }: DiffViewerProps) {
  return (
    <div className="space-y-2">
      {items.map((item, idx) => (
        <div
          key={idx}
          className="border border-gray-800 rounded p-3 bg-gray-900/50"
        >
          <div className="flex items-center justify-between mb-1">
            <span className="font-mono text-sm text-gray-200">{item.object_name}</span>
            <div className="flex items-center gap-2">
              <span className="text-xs text-gray-500">{item.object_type}</span>
              <StatusBadge status={item.action} />
            </div>
          </div>
          <p className="text-xs text-gray-400">{item.details}</p>
        </div>
      ))}
      {items.length === 0 && (
        <p className="text-center text-gray-500 py-4">No items to display</p>
      )}
    </div>
  );
}
