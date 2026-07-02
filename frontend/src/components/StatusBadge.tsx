interface StatusBadgeProps {
  status: string;
  size?: "sm" | "md";
}

const colorMap: Record<string, string> = {
  connected: "bg-green-500/20 text-green-400",
  disconnected: "bg-red-500/20 text-red-400",
  pass: "bg-green-500/20 text-green-400",
  warn: "bg-yellow-500/20 text-yellow-400",
  fail: "bg-red-500/20 text-red-400",
  info: "bg-blue-500/20 text-blue-400",
  success: "bg-green-500/20 text-green-400",
  partial: "bg-yellow-500/20 text-yellow-400",
  failed: "bg-red-500/20 text-red-400",
  stopped_on_conflict: "bg-red-500/20 text-red-400",
  skip: "bg-gray-500/20 text-gray-400",
  create: "bg-blue-500/20 text-blue-400",
  update: "bg-yellow-500/20 text-yellow-400",
  conflict: "bg-red-500/20 text-red-400",
  deployed: "bg-green-500/20 text-green-400",
  deploying: "bg-yellow-500/20 text-yellow-400",
  timeout: "bg-yellow-500/20 text-yellow-400",
};

export default function StatusBadge({ status, size = "sm" }: StatusBadgeProps) {
  const color = colorMap[status.toLowerCase()] || "bg-gray-500/20 text-gray-400";
  const sizeClass = size === "sm" ? "px-2 py-0.5 text-xs" : "px-3 py-1 text-sm";

  return (
    <span className={`inline-flex items-center rounded-full font-medium ${color} ${sizeClass}`}>
      {status}
    </span>
  );
}
