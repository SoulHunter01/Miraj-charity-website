import { Link } from "react-router-dom";
import { MessageCircle } from "lucide-react";

export default function ChatHelpButton({ to = "/chatbot", className = "" }) {
  return (
    <Link
      to={to}
      aria-label="Need help? Talk to our AI assistant"
      className={[
        "fixed bottom-6 right-6 z-50",
        "group flex items-center gap-3 rounded-full bg-white/95 backdrop-blur",
        "border border-emerald-100 shadow-lg hover:shadow-xl",
        "px-3 py-2 sm:px-4 sm:py-2.5",
        "transition-all focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500 focus-visible:ring-offset-2",
        className,
      ].join(" ")}
    >
      <span className="inline-flex h-10 w-10 items-center justify-center rounded-full bg-emerald-600 text-white shadow-sm">
        <MessageCircle className="h-5 w-5" />
      </span>

      <span className="hidden sm:flex items-center gap-3">
        <span className="h-9 w-px bg-emerald-200" />
        <span className="flex flex-col leading-tight pr-1">
          <span className="text-[13px] font-semibold text-gray-900">
            Need help?
          </span>
          <span className="text-[12px] text-emerald-700 font-medium">
            Talk to our AI assistant
          </span>
        </span>
      </span>
    </Link>
  );
}

