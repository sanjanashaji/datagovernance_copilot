"use client";

import { useState, useRef, useEffect } from "react";
import { motion } from "framer-motion";
import { Send, Bot, User, Loader2, MessageSquare, Sparkles } from "lucide-react";
import PageHeader, { AnimatedCard } from "@/components/ui/PageHeader";
import { api } from "@/lib/api";

interface Message {
  role: "user" | "assistant";
  content: string;
  agent?: string;
}

const SUGGESTIONS = [
  "Which tables contain PII?",
  "Where is email stored in my datasets?",
  "Show quality issues across uploaded data",
  "What happens if I drop a column?",
  "Who owns the customers dataset?",
];

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: "assistant",
      content: "Hello! I'm your AI Data Governance Copilot. Ask me about your uploaded datasets, metadata, lineage, quality, compliance, or schema changes.",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState<string>();
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async (text: string) => {
    if (!text.trim() || loading) return;
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setLoading(true);
    try {
      const res = await api.chat(text, sessionId);
      setSessionId(res.session_id);
      setMessages((prev) => [...prev, { role: "assistant", content: res.response, agent: res.agent_used }]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: `Error: ${err instanceof Error ? err.message : "Failed to get response"}` },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex h-[calc(100vh-4rem)] flex-col">
      <PageHeader
        icon={MessageSquare}
        title="AI Governance Copilot"
        description="Ask questions in plain English about your organization's data — powered by Groq and LangGraph agents."
        badge="Multi-Agent"
      />

      <AnimatedCard className="flex flex-1 flex-col overflow-hidden" delay={0.1}>
        <div className="flex-1 space-y-4 overflow-y-auto p-6">
          {messages.map((msg, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className={`flex gap-3 ${msg.role === "user" ? "justify-end" : ""}`}
            >
              {msg.role === "assistant" && (
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-brand-500 to-purple-600">
                  <Bot className="h-4 w-4 text-white" />
                </div>
              )}
              <div
                className={`max-w-[80%] rounded-2xl px-4 py-3 ${
                  msg.role === "user" ? "bg-brand-600 text-white" : "bg-slate-900/80 text-slate-100"
                }`}
              >
                <p className="whitespace-pre-wrap text-sm leading-relaxed">{msg.content}</p>
                {msg.agent && (
                  <p className="mt-2 flex items-center gap-1 text-xs text-slate-400">
                    <Sparkles className="h-3 w-3" /> {msg.agent} agent
                  </p>
                )}
              </div>
              {msg.role === "user" && (
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-slate-700">
                  <User className="h-4 w-4 text-white" />
                </div>
              )}
            </motion.div>
          ))}
          {loading && (
            <div className="flex items-center gap-2 text-slate-400">
              <Loader2 className="h-4 w-4 animate-spin" />
              <span className="text-sm">Analyzing your data...</span>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        <div className="border-t border-slate-700/50 p-4">
          <div className="mb-3 flex flex-wrap gap-2">
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                onClick={() => sendMessage(s)}
                className="rounded-full border border-slate-600/80 bg-slate-900/50 px-3 py-1.5 text-xs text-slate-300 transition hover:border-brand-500 hover:text-white"
              >
                {s}
              </button>
            ))}
          </div>
          <form onSubmit={(e) => { e.preventDefault(); sendMessage(input); }} className="flex gap-2">
            <input
              className="input flex-1"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about metadata, lineage, quality, PII, or schema impact..."
              disabled={loading}
            />
            <button type="submit" className="btn-primary flex items-center gap-2" disabled={loading}>
              <Send className="h-4 w-4" /> Send
            </button>
          </form>
        </div>
      </AnimatedCard>
    </div>
  );
}
