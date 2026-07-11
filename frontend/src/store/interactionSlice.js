import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import { api } from "../api/api";

const emptyForm = {
  hcpNameRaw: "",
  interactionType: "Meeting",
  interactionDate: new Date().toISOString().slice(0, 10),
  attendees: "",
  topicsDiscussed: "",
  materialsShared: [],
  samplesDistributed: [],
  sentiment: "Neutral",
  outcomes: "",
  followUpActions: "",
};

export const submitInteraction = createAsyncThunk(
  "interaction/submit",
  async (_, { getState }) => {
    const { form } = getState().interaction;
    const payload = {
      hcp_name_raw: form.hcpNameRaw || null,
      interaction_type: form.interactionType,
      interaction_date: form.interactionDate
        ? new Date(form.interactionDate).toISOString()
        : null,
      attendees: form.attendees || null,
      topics_discussed: form.topicsDiscussed || null,
      materials_shared: form.materialsShared,
      samples_distributed: form.samplesDistributed,
      sentiment: form.sentiment,
      outcomes: form.outcomes || null,
      follow_up_actions: form.followUpActions || null,
      source: "form",
    };
    return api.createInteraction(payload);
  }
);

const interactionSlice = createSlice({
  name: "interaction",
  initialState: {
    form: emptyForm,
    lastSaved: null,
    aiSuggestedFollowups: [],
    status: "idle", // idle | loading | succeeded | failed
    error: null,
  },
  reducers: {
    updateField(state, action) {
      const { field, value } = action.payload;
      state.form[field] = value;
    },
    addMaterial(state, action) {
      if (action.payload && !state.form.materialsShared.includes(action.payload)) {
        state.form.materialsShared.push(action.payload);
      }
    },
    removeMaterial(state, action) {
      state.form.materialsShared = state.form.materialsShared.filter((m) => m !== action.payload);
    },
    addSample(state, action) {
      if (action.payload && !state.form.samplesDistributed.includes(action.payload)) {
        state.form.samplesDistributed.push(action.payload);
      }
    },
    removeSample(state, action) {
      state.form.samplesDistributed = state.form.samplesDistributed.filter((s) => s !== action.payload);
    },
    resetForm(state) {
      state.form = { ...emptyForm, interactionDate: new Date().toISOString().slice(0, 10) };
    },
    // Called when the AI chat panel logs/edits an interaction, so the structured
    // form on the left stays in sync with what the assistant just did.
    hydrateFromAgent(state, action) {
      const i = action.payload;
      if (!i) return;
      state.form.hcpNameRaw = i.hcp_name_raw || state.form.hcpNameRaw;
      state.form.interactionType = i.interaction_type || state.form.interactionType;
      state.form.attendees = i.attendees || state.form.attendees;
      state.form.topicsDiscussed = i.topics_discussed || state.form.topicsDiscussed;
      state.form.materialsShared = i.materials_shared?.length ? i.materials_shared : state.form.materialsShared;
      state.form.samplesDistributed = i.samples_distributed?.length ? i.samples_distributed : state.form.samplesDistributed;
      state.form.sentiment = i.sentiment || state.form.sentiment;
      state.form.outcomes = i.outcomes || state.form.outcomes;
      state.form.followUpActions = i.follow_up_actions || state.form.followUpActions;
      state.lastSaved = i;
      state.aiSuggestedFollowups = i.ai_suggested_followups || [];
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(submitInteraction.pending, (state) => {
        state.status = "loading";
      })
      .addCase(submitInteraction.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.lastSaved = action.payload;
      })
      .addCase(submitInteraction.rejected, (state, action) => {
        state.status = "failed";
        state.error = action.error.message;
      });
  },
});

export const {
  updateField,
  addMaterial,
  removeMaterial,
  addSample,
  removeSample,
  resetForm,
  hydrateFromAgent,
} = interactionSlice.actions;

export default interactionSlice.reducer;
