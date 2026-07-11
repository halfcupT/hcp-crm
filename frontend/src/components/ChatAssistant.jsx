import { useState, useRef, useEffect } from "react";
import { useDispatch, useSelector } from "react-redux";
import { addUserMessage, sendMessage } from "../store/chatSlice";
import { hydrateFromAgent } from "../store/interactionSlice";

const TOOL_LABELS = {
  log_interaction: "Logged interaction",
  edit_interaction: "Edited interaction",
  summarize_notes: "Summarized notes",
  suggest_followups: "Suggested follow-ups",
  search_hcp_materials: "Searched records",
};

export default function ChatAssistant() {
  const dispatch = useDispatch();
  const messages = useSelector((s) => s.chat.messages);
  const status = useSelector((s) => s.chat.status);
  const [input, setInput] = useState("");
  const logRef = useRef(null);

  useEffect(() => {
    logRef.current?.scrollTo({ top: logRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  const handleSend = async () => {
    const text = input.trim();
    if (!text) return;
    dispatch(addUserMessage(text));
    setInput("");
    const result = await dispatch(sendMessage(text));
    if (result.payload?.interaction) {
      dispatch(hydrateFromAgent(result.payload.interaction));
    }
  };

  return (
    <div className="ai-panel">
      <div className="ai-panel-header">
        <span className="ai-dot" />
        <span className="title">AI Assistant</span>
        <span className="desc">Log interaction via chat</span>
      </div>
      <div className="chat-hint">
        Powered by Groq (gemma2-9b-it) + LangGraph — describe a visit, ask to edit a log,
        get follow-up ideas, or search for an HCP.
      </div>

      <div className="chat-log" ref={logRef}>
        {messages.map((m, idx) => (
          <div key={idx} className={`chat-bubble ${m.role === "user" ? "user" : "assistant"}`}>
            {m.toolCalls?.length > 0 && (
              <span className="tool-tag">
                {m.toolCalls.map((t) => TOOL_LABELS[t] || t).join(" · ")}
              </span>
            )}
            {m.text}
          </div>
        ))}
        {status === "loading" && (
          <div className="chat-bubble assistant">Thinking…</div>
        )}
      </div>

      <button type="button" className="mic-btn" title="Voice note (requires consent)">
        🎙 Summarize from Voice Note
      </button>

      <div className="chat-input-row" style={{ marginTop: 10 }}>
        <input
          placeholder="Describe interaction..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleSend()}
        />
        <button className="btn btn-ai" onClick={handleSend} disabled={status === "loading"}>
          Log
        </button>
      </div>
    </div>
  );
}
