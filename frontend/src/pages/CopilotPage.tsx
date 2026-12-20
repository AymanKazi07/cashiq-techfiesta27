import React, { useEffect, useRef, useState } from "react";
import { Bot, Send, Trash2, Wrench } from "lucide-react";
import { api } from "@/services/api";
import { Badge, Button, Card } from "@/components/ui/Primitives";

export const CopilotPage: React.FC = () => {
  const [messages, setMessages] = useState<any[]>([]);
  const [prompts, setPrompts] = useState<string[]>([]);
  const [llmMode, setLlmMode] = useState("");
  const [sessionId, setSessionId] = useState<number | null>(null);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    Promise.all([api.get("/copilot/prompts"), api.get("/copilot/history")]).then(([p, h]) => {
      setPrompts(p.data.prompts || []);
      setLlmMode(p.data.llm_mode || "");
      setSessionId(h.data.session_id);
      setMessages(h.data.messages || []);
    });
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async (text: string) => {
    const q = text.trim();
    if (!q || sending) return;
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: q }]);
    setSending(true);
    try {
      const { data } = await api.post("/copilot/chat", { message: q, session_id: sessionId });
      setSessionId(data.session_id);
      setMessages((prev) => [...prev, { role: "assistant", content: data.reply, tools_used: data.tools_used }]);
    } catch {
      setMessages((prev) => [...prev, { role: "assistant", content: "Sorry, I encountered an error calculating your financial data." }]);
    } finally {
      setSending(false);
    }
  };

  const clearHistory = async () => {
    await api.delete("/copilot/history");
    setMessages([]);
    setSessionId(null);
  };

  return (
    <div className="h-[calc(100vh-10rem)] flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-lg bg-teal-600 text-white flex items-center justify-center"><Bot className="w-5 h-5" /></div>
          <div>
            <h1 className="text-xl font-bold tracking-tight">CashIQ Copilot</h1>
            <p className="text-xs text-slate-500">Grounded in your live database calculations · Engine: {llmMode || "Grounded Financial Context"}</p>
          </div>
        </div>
        <Button variant="outline" size="sm" onClick={clearHistory}><Trash2 className="w-3.5 h-3.5" /> Clear Chat</Button>
      </div>

      <Card className="flex-1 flex flex-col overflow-hidden">
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {messages.length === 0 && (
            <div className="py-6 space-y-4">
              <p className="text-sm text-center text-slate-500">Ask anything about your actual balances, spending, subscriptions, forecasts, or affordability:</p>
              <div className="flex flex-wrap justify-center gap-2 max-w-2xl mx-auto">
                {prompts.map((p) => (
                  <button
                    key={p}
                    onClick={() => sendMessage(p)}
                    className="px-3 py-1.5 rounded-full text-xs border border-slate-200 dark:border-slate-700 hover:border-teal-500 hover:bg-teal-50/50 dark:hover:bg-teal-950/40 transition-colors"
                  >
                    {p}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((m, i) => (
            <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div
                className={`max-w-[82%] rounded-xl px-4 py-3 text-xs leading-relaxed whitespace-pre-wrap ${
                  m.role === "user"
                    ? "bg-teal-600 text-white"
                    : "bg-slate-100 dark:bg-slate-800 text-slate-900 dark:text-slate-100"
                }`}
              >
                {m.content}
                {m.tools_used?.length > 0 && (
                  <div className="mt-2 pt-2 border-t border-slate-200/60 dark:border-slate-700 flex flex-wrap items-center gap-1.5">
                    <Wrench className="w-3 h-3 text-slate-400" />
                    {m.tools_used.map((t: string) => <Badge key={t} variant="muted" className="text-[10px]">{t}</Badge>)}
                  </div>
                )}
              </div>
            </div>
          ))}
          {sending && <p className="text-xs text-slate-400">CashIQ Copilot is querying your financial metrics...</p>}
          <div ref={bottomRef} />
        </div>

        <form
          onSubmit={(e) => { e.preventDefault(); sendMessage(input); }}
          className="p-3 border-t border-slate-200 dark:border-slate-800 flex gap-2"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask e.g. 'Can I afford a ₹15,000 purchase next month?'"
            className="flex-1 px-3.5 py-2 text-sm rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-navy-950 focus:outline-none focus:ring-2 focus:ring-teal-500/40"
          />
          <Button type="submit" disabled={sending || !input.trim()}><Send className="w-4 h-4" /></Button>
        </form>
      </Card>
    </div>
  );
};
