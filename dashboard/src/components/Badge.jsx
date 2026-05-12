import clsx from "clsx";

const variants = {
  active: "bg-green-500/20 text-green-400 border-green-500/30",
  testing: "bg-yellow-500/20 text-yellow-400 border-yellow-500/30",
  scaling: "bg-blue-500/20 text-blue-400 border-blue-500/30",
  paused: "bg-gray-500/20 text-gray-400 border-gray-500/30",
  stopped: "bg-red-500/20 text-red-400 border-red-500/30",
  approved: "bg-green-500/20 text-green-400 border-green-500/30",
  rejected: "bg-red-500/20 text-red-400 border-red-500/30",
  pending_analysis: "bg-yellow-500/20 text-yellow-400 border-yellow-500/30",
  winner: "bg-purple-500/20 text-purple-400 border-purple-500/30",
  meta_ads: "bg-blue-500/20 text-blue-300 border-blue-500/30",
  google_ads: "bg-red-500/20 text-red-300 border-red-500/30",
  tiktok_ads: "bg-pink-500/20 text-pink-300 border-pink-500/30",
};

export default function Badge({ label, variant = "active" }) {
  return (
    <span
      className={clsx(
        "inline-flex items-center px-2 py-0.5 rounded-md text-xs font-medium border",
        variants[variant] || variants.active
      )}
    >
      {label}
    </span>
  );
}
