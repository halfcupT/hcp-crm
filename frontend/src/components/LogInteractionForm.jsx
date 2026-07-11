import { useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import {
  updateField,
  addMaterial,
  removeMaterial,
  addSample,
  removeSample,
  submitInteraction,
  resetForm,
} from "../store/interactionSlice";

const SENTIMENTS = ["Positive", "Neutral", "Negative"];

export default function LogInteractionForm() {
  const dispatch = useDispatch();
  const form = useSelector((s) => s.interaction.form);
  const status = useSelector((s) => s.interaction.status);
  const aiSuggestedFollowups = useSelector((s) => s.interaction.aiSuggestedFollowups);

  const [materialInput, setMaterialInput] = useState("");
  const [sampleInput, setSampleInput] = useState("");

  const set = (field) => (e) =>
    dispatch(updateField({ field, value: e.target.value }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    await dispatch(submitInteraction());
  };

  return (
    <div className="panel">
      <h2 className="panel-title">Interaction Details</h2>
      <form onSubmit={handleSubmit}>
        <div className="field-row">
          <div className="field">
            <label>HCP Name</label>
            <input
              placeholder="Search or select HCP..."
              value={form.hcpNameRaw}
              onChange={set("hcpNameRaw")}
            />
          </div>
          <div className="field">
            <label>Interaction Type</label>
            <select value={form.interactionType} onChange={set("interactionType")}>
              <option>Meeting</option>
              <option>Call</option>
              <option>Virtual</option>
              <option>Conference</option>
            </select>
          </div>
        </div>

        <div className="field-row">
          <div className="field">
            <label>Date</label>
            <input type="date" value={form.interactionDate} onChange={set("interactionDate")} />
          </div>
          <div className="field">
            <label>Attendees</label>
            <input
              placeholder="Enter names or search..."
              value={form.attendees}
              onChange={set("attendees")}
            />
          </div>
        </div>

        <div className="field full" style={{ marginBottom: 14 }}>
          <label>Topics Discussed</label>
          <textarea
            rows={3}
            placeholder="Enter key discussion points..."
            value={form.topicsDiscussed}
            onChange={set("topicsDiscussed")}
          />
        </div>

        <div className="field full" style={{ marginBottom: 14 }}>
          <label>Materials Shared</label>
          <div className="add-inline">
            <input
              placeholder="Search/Add material..."
              value={materialInput}
              onChange={(e) => setMaterialInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && materialInput.trim()) {
                  e.preventDefault();
                  dispatch(addMaterial(materialInput.trim()));
                  setMaterialInput("");
                }
              }}
            />
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => {
                if (materialInput.trim()) {
                  dispatch(addMaterial(materialInput.trim()));
                  setMaterialInput("");
                }
              }}
            >
              Add
            </button>
          </div>
          <div className="chip-list">
            {form.materialsShared.length === 0 && (
              <span style={{ color: "var(--color-text-secondary)", fontSize: 12 }}>No materials added</span>
            )}
            {form.materialsShared.map((m) => (
              <span className="chip" key={m}>
                {m}
                <button type="button" onClick={() => dispatch(removeMaterial(m))}>✕</button>
              </span>
            ))}
          </div>
        </div>

        <div className="field full" style={{ marginBottom: 14 }}>
          <label>Samples Distributed</label>
          <div className="add-inline">
            <input
              placeholder="Add sample..."
              value={sampleInput}
              onChange={(e) => setSampleInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && sampleInput.trim()) {
                  e.preventDefault();
                  dispatch(addSample(sampleInput.trim()));
                  setSampleInput("");
                }
              }}
            />
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => {
                if (sampleInput.trim()) {
                  dispatch(addSample(sampleInput.trim()));
                  setSampleInput("");
                }
              }}
            >
              Add
            </button>
          </div>
          <div className="chip-list">
            {form.samplesDistributed.length === 0 && (
              <span style={{ color: "var(--color-text-secondary)", fontSize: 12 }}>No samples added</span>
            )}
            {form.samplesDistributed.map((s) => (
              <span className="chip" key={s}>
                {s}
                <button type="button" onClick={() => dispatch(removeSample(s))}>✕</button>
              </span>
            ))}
          </div>
        </div>

        <div className="field full" style={{ marginBottom: 14 }}>
          <label>Observed/Inferred HCP Sentiment</label>
          <div className="pill-group">
            {SENTIMENTS.map((s) => (
              <button
                type="button"
                key={s}
                className={`pill ${form.sentiment === s ? `active ${s.toLowerCase()}` : ""}`}
                onClick={() => dispatch(updateField({ field: "sentiment", value: s }))}
              >
                {s}
              </button>
            ))}
          </div>
        </div>

        <div className="field full" style={{ marginBottom: 14 }}>
          <label>Outcomes</label>
          <textarea
            rows={2}
            placeholder="Key outcomes or agreements..."
            value={form.outcomes}
            onChange={set("outcomes")}
          />
        </div>

        <div className="field full" style={{ marginBottom: 14 }}>
          <label>Follow-up Actions</label>
          <textarea
            rows={2}
            placeholder="Enter next steps or tasks..."
            value={form.followUpActions}
            onChange={set("followUpActions")}
          />
        </div>

        {aiSuggestedFollowups.length > 0 && (
          <div className="followups">
            <div className="label">✦ AI Suggested Follow-ups</div>
            <ul>
              {aiSuggestedFollowups.map((f, idx) => (
                <li key={idx}>{f}</li>
              ))}
            </ul>
          </div>
        )}

        <div style={{ display: "flex", gap: 10, marginTop: 18 }}>
          <button type="submit" className="btn btn-primary" disabled={status === "loading"}>
            {status === "loading" ? "Saving..." : "Save Interaction"}
          </button>
          <button type="button" className="btn btn-secondary" onClick={() => dispatch(resetForm())}>
            Clear
          </button>
        </div>
      </form>
    </div>
  );
}
