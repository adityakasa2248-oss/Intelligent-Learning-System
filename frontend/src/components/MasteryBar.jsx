export default function MasteryBar({ name, probability, level, attempts, accuracyPercent }) {
  const pct = Math.round(Math.max(0, Math.min(1, probability)) * 100);
  const color =
    level === "mastered"
      ? "bg-emerald-500"
      : level === "developing"
      ? "bg-blue-600"
      : "bg-violet-600";
  const badge =
    level === "mastered"
      ? "bg-emerald-50 text-emerald-700 border-emerald-200"
      : level === "developing"
      ? "bg-blue-50 text-blue-700 border-blue-200"
      : "bg-violet-50 text-violet-700 border-violet-200";
  const labelText =
    level === "mastered"
      ? "Mastered"
      : level === "developing"
      ? "Developing"
      : "Needs Support";

  return (
    <div className="space-y-1.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="text-sm font-semibold text-slate-800">{name}</span>
          <span className={`rounded-full border px-2 py-0.5 text-[11px] font-medium ${badge}`}>
            {labelText}
          </span>
        </div>
        <div className="text-xs font-medium text-slate-600">
          <span className="font-bold text-slate-900">{pct}%</span> mastery
          {typeof attempts === "number" && (
            <span className="ml-2 text-slate-400">
              ({attempts} q{typeof accuracyPercent === "number" && attempts > 0 ? ` · ${accuracyPercent}% acc` : ""})
            </span>
          )}
        </div>
      </div>
      <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
        <div
          className={`h-full rounded-full transition-all duration-300 ${color}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}
