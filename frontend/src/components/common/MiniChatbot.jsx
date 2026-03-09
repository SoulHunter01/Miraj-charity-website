import { useState } from "react";
import { MessageCircle, X } from "lucide-react";
import { apiJson } from "../../services/apiAuth";

/**
 * Floating mini chatbot used on fundraiser steps.
 * Props:
 * - step: string (e.g. "category", "details", "basic", "payout")
 * - fundraiserId: optional ID for extra context
 */
export default function MiniChatbot({ step, fundraiserId }) {
  const [open, setOpen] = useState(true);
  const [messages, setMessages] = useState([
    {
      from: "bot",
      text:
        step === "category"
          ? "Hi! I can help you pick the right fundraiser category. Tell me what your cause is about."
          : step === "basic"
          ? "Hi! I can help you write a clear title, choose a category, and set a realistic target amount."
          : step === "details"
          ? "Hi! I can help you describe your story, what the funds are for, and which photos/docs help build trust."
          : step === "payout"
          ? "Hi! I can help you choose payout methods and explain how and when funds are transferred."
          : "Hi! I can guide you through each step of creating your fundraiser. Ask me anything here.",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [threadId, setThreadId] = useState(null);

  const handleSend = async (e) => {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || loading) return;

    const userMsg = { from: "user", text: trimmed };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);

    try {
      const body = {
        message: trimmed,
        assistant_id: "default",
        thread_id: threadId,
        step,
        fundraiser_id: fundraiserId,
      };

      const data = await apiJson("/api/auth/chatbot/message/", {
        method: "POST",
        auth: true,
        body,
      });

      if (data?.thread_id) {
        setThreadId(data.thread_id);
      }

      const replyText =
        data?.reply ||
        "I'm here to help with this step. You can ask about what to write, which options to choose, or anything else.";

      setMessages((prev) => [...prev, { from: "bot", text: replyText }]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          from: "bot",
          text:
            err?.message ||
            "Sorry, I couldn't reach the assistant right now. Please try again in a moment.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="fixed bottom-6 right-6 z-40 flex items-center gap-2 rounded-full bg-emerald-600 px-4 py-2 text-sm font-semibold text-white shadow-lg hover:bg-emerald-700"
      >
        <MessageCircle className="h-4 w-4" />
        Helper
      </button>
    );
  }

  return (
    <div className="fixed bottom-6 right-6 z-40 w-[320px] max-w-[90vw] rounded-2xl bg-white shadow-2xl border border-emerald-100 flex flex-col overflow-hidden">
      <div className="flex items-center justify-between px-4 py-2.5 bg-emerald-600 text-white">
        <div className="flex items-center gap-2">
          <span className="inline-flex h-7 w-7 items-center justify-center rounded-full bg-white/10">
            <MessageCircle className="h-4 w-4" />
          </span>
          <div className="flex flex-col leading-tight">
            <span className="text-xs font-semibold">Fundraiser helper</span>
            <span className="text-[11px] text-emerald-100">
              Ask questions about this step
            </span>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setOpen(false)}
          className="p-1 rounded-full hover:bg-white/10"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="flex-1 max-h-[260px] overflow-y-auto px-3 py-2 space-y-2 bg-slate-50/70">
        {messages.map((m, idx) => (
          <div
            key={idx}
            className={`flex ${m.from === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={[
                "max-w-[80%] rounded-2xl px-3 py-2 text-xs shadow-sm",
                m.from === "user"
                  ? "bg-emerald-600 text-white rounded-br-sm"
                  : "bg-white text-slate-800 border border-emerald-50 rounded-bl-sm",
              ].join(" ")}
            >
              {m.text}
            </div>
          </div>
        ))}
      </div>

      <form onSubmit={handleSend} className="border-t border-slate-100 bg-white px-3 py-2">
        <div className="flex items-center gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask for help with this step…"
            className="flex-1 rounded-full border border-emerald-200 bg-slate-50 px-3 py-1.5 text-xs outline-none focus:border-emerald-400 focus:bg-white"
          />
          <button
            type="submit"
            disabled={!input.trim() || loading}
            className="inline-flex items-center justify-center rounded-full bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white shadow-sm hover:bg-emerald-700 disabled:bg-emerald-300"
          >
            {loading ? "…" : "Send"}
          </button>
        </div>
      </form>
    </div>
  );
}

