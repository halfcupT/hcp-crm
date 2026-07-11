import LogInteractionForm from "./components/LogInteractionForm";
import ChatAssistant from "./components/ChatAssistant";

export default function App() {
  return (
    <div className="app-shell">
      <header className="app-header">
        <div>
          <h1>Log HCP Interaction</h1>
          <div className="subtitle">AI-First CRM · Healthcare Professional Module</div>
        </div>
      </header>

      <div className="screen-grid">
        <LogInteractionForm />
        <ChatAssistant />
      </div>
    </div>
  );
}
