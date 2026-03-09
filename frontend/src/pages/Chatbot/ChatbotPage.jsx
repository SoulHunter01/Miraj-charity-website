import Navbar from "../../components/common/Navbar";
import Footer from "../../components/common/Footer";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiJson } from "../../services/apiAuth";

export default function ChatbotPage() {
  const navigate = useNavigate();
  const [messages, setMessages] = useState([
    {
      from: "bot",
      text: "Hi! I’m your GoFundMe-style assistant. Ask me anything about starting or supporting a fundraiser.",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [threadId, setThreadId] = useState(null);

  const handleSend = async (e) => {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || loading) return;

    const newUserMessage = { from: "user", text: trimmed };
    setMessages((prev) => [...prev, newUserMessage]);
    setInput("");
    setLoading(true);

    try {
      const body = {
        message: trimmed,
        assistant_id: "default",
        thread_id: threadId,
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
        "I'm here to help with your fundraising questions. Try asking me how to start or improve your campaign.";

      setMessages((prev) => [...prev, { from: "bot", text: replyText }]);

      // Simple client-side intent detection: if user asks about starting a fundraiser,
      // navigate them into the start flow.
      const lower = trimmed.toLowerCase();
      if (
        lower.includes("start a fundraiser") ||
        lower.includes("open a fundraiser") ||
        lower.includes("create a fundraiser")
      ) {
        // go to category step; helper bot on those pages will keep assisting
        navigate("/fundraisers/category");
      }
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          from: "bot",
          text:
            err?.message ||
            "Sorry, I couldn't reach the AI assistant right now. Please try again in a moment.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#eaf6ff] flex flex-col">
      <Navbar />

      <main className="flex-1">
        <div className="mx-auto max-w-5xl px-4 sm:px-6 lg:px-8 py-10">
          <div className="grid gap-8 lg:grid-cols-[1.2fr_minmax(0,1.6fr)] items-start">
            {/* Left: intro / context */}
            <section className="space-y-4">
              <span className="inline-flex items-center rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700 border border-emerald-200">
                AI Assistant (Beta)
              </span>
              <h1 className="text-3xl sm:text-4xl font-bold text-slate-900">
                Get instant help with your{" "}
                <span className="text-emerald-600">fundraising journey</span>
              </h1>
              <p className="text-sm sm:text-base text-slate-600 leading-relaxed">
                Ask questions about how to start a fundraiser, how payouts work, how donors see your
                campaign, or anything else about using the platform. This assistant will soon be
                powered by a smarter AI tuned for charity use-cases.
              </p>

              <div className="rounded-2xl bg-white/80 border border-emerald-100 shadow-sm p-4 space-y-2">
                <p className="text-xs font-semibold text-slate-700 uppercase tracking-wide">
                  Try asking:
                </p>
                <ul className="list-disc list-inside text-sm text-slate-600 space-y-1">
                  <li>“How do I start a fundraiser for medical expenses?”</li>
                  <li>“What details should I add to make my campaign trustworthy?”</li>
                  <li>“How are donations transferred to my bank account?”</li>
                </ul>
              </div>
            </section>

            {/* Right: chat window */}
            <section className="rounded-2xl bg-white shadow-lg border border-emerald-100 flex flex-col h-[460px]">
              <div className="flex items-center gap-3 px-5 py-4 border-b border-slate-100 bg-[#dff1ff]">
                <div className="h-9 w-9 rounded-full bg-emerald-600 flex items-center justify-center text-white font-semibold">
                  AI
                </div>
                <div>
                  <p className="text-sm font-semibold text-slate-900">Charity Assistant</p>
                  <p className="text-xs text-slate-500">Here to guide your fundraising</p>
                </div>
              </div>

              <div className="flex-1 overflow-y-auto px-4 py-3 space-y-3 bg-slate-50/60">
                {messages.map((m, idx) => (
                  <div
                    key={idx}
                    className={`flex ${m.from === "user" ? "justify-end" : "justify-start"}`}
                  >
                    <div
                      className={[
                        "max-w-[80%] rounded-2xl px-4 py-3 text-sm shadow-sm",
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

              <form onSubmit={handleSend} className="border-t border-slate-100 bg-white px-4 py-3">
                <div className="flex items-center gap-2">
                  <input
                    type="text"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    placeholder="Type your question about fundraisers…"
                    className="flex-1 rounded-full border border-emerald-200 bg-slate-50 px-4 py-2 text-sm outline-none focus:border-emerald-400 focus:bg-white"
                  />
                  <button
                    type="submit"
                    className="inline-flex items-center justify-center rounded-full bg-emerald-600 px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-emerald-700 disabled:bg-emerald-300 disabled:cursor-not-allowed"
                    disabled={!input.trim() || loading}
                  >
                    {loading ? "Thinking..." : "Send"}
                  </button>
                </div>
              </form>
            </section>
          </div>
        </div>
      </main>

      <Footer />
    </div>
  );
}

