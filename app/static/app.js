const state = {
  emails: [],
  selected: null,
  mailboxId: null,
};

const nodes = {
  emailList: document.getElementById("emailList"),
  countBadge: document.getElementById("countBadge"),
  searchInput: document.getElementById("searchInput"),
  mailboxSelect: document.getElementById("mailboxSelect"),
  maxItemsSelect: document.getElementById("maxItemsSelect"),
  refreshBtn: document.getElementById("refreshBtn"),
  generateBtn: document.getElementById("generateBtn"),
  mailboxContext: document.getElementById("mailboxContext"),
  aiStatus: document.getElementById("aiStatus"),
  emptyState: document.getElementById("emptyState"),
  detailCard: document.getElementById("detailCard"),
  detailSubject: document.getElementById("detailSubject"),
  detailDate: document.getElementById("detailDate"),
  detailSender: document.getElementById("detailSender"),
  detailSenderMail: document.getElementById("detailSenderMail"),
  detailAttachments: document.getElementById("detailAttachments"),
  detailBody: document.getElementById("detailBody"),
  subjectInput: document.getElementById("subjectInput"),
  toInput: document.getElementById("toInput"),
  instructionsInput: document.getElementById("instructionsInput"),
  draftTextarea: document.getElementById("draftTextarea"),
  saveDraftBtn: document.getElementById("saveDraftBtn"),
  sendBtn: document.getElementById("sendBtn"),
  toast: document.getElementById("toast"),
};

function showToast(message, ms = 2800) {
  nodes.toast.textContent = message;
  nodes.toast.classList.remove("hidden");
  window.setTimeout(() => nodes.toast.classList.add("hidden"), ms);
}

function safeDate(value) {
  if (!value) return "";
  const dt = new Date(value);
  if (Number.isNaN(dt.getTime())) return value;
  return dt.toLocaleString("es-ES");
}

async function request(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    const msg = payload.detail || `Error HTTP ${response.status}`;
    throw new Error(msg);
  }

  return response.json();
}

async function checkAiStatus() {
  try {
    const data = await request("/api/ai/status");
    if (data.ok && data.model_available) {
      nodes.aiStatus.textContent = `IA: lista (${data.model})`;
      nodes.aiStatus.className = "ai-pill ai-pill-ok";
      return;
    }

    const modelInfo = data.model ? `Modelo ${data.model} no disponible` : "Modelo no configurado";
    nodes.aiStatus.textContent = "IA: revisar Ollama";
    nodes.aiStatus.className = "ai-pill ai-pill-warning";
    showToast(`${modelInfo}. Ejecuta: ollama pull ${data.model || "<modelo>"}`);
  } catch (error) {
    nodes.aiStatus.textContent = "IA: Ollama apagado";
    nodes.aiStatus.className = "ai-pill ai-pill-warning";
    showToast("Arranca Ollama con: ollama serve");
  }
}

async function loadMailboxContext() {
  try {
    const params = new URLSearchParams();
    if (state.mailboxId) params.set("mailbox_id", state.mailboxId);
    const data = await request(`/api/mailbox?${params.toString()}`);
    const email = data.exchange_email || "(sin correo)";
    const user = data.exchange_user || "(sin usuario)";
    nodes.mailboxContext.textContent = `Buzon: ${email} | Usuario: ${user}`;
  } catch (_error) {
    nodes.mailboxContext.textContent = "Buzon: no disponible";
  }
}

async function loadMailboxes() {
  try {
    const data = await request("/api/mailboxes");
    const items = Array.isArray(data.items) ? data.items : [];
    const defaultId = data.default_mailbox_id || null;

    nodes.mailboxSelect.innerHTML = "";
    items.forEach((item) => {
      const option = document.createElement("option");
      option.value = item.id;
      const label = item.label || item.id;
      const email = item.exchange_email ? ` - ${item.exchange_email}` : "";
      option.textContent = `${label}${email}`;
      nodes.mailboxSelect.appendChild(option);
    });

    if (items.length) {
      const resolved =
        items.find((item) => item.id === defaultId)?.id ||
        items[0].id;
      state.mailboxId = resolved;
      nodes.mailboxSelect.value = resolved;
    }
  } catch (_error) {
    nodes.mailboxSelect.innerHTML = '<option value="">Buzon no disponible</option>';
    state.mailboxId = null;
  }
}

function renderEmailList() {
  nodes.emailList.innerHTML = "";
  nodes.countBadge.textContent = String(state.emails.length);

  state.emails.forEach((email, idx) => {
    const card = document.createElement("div");
    card.className = "email-item";
    card.style.animationDelay = `${idx * 18}ms`;

    if (state.selected && state.selected.id === email.id) {
      card.classList.add("active");
    }

    const subject = email.asunto || "(sin asunto)";
    const from = email.remitente || "Desconocido";
    const date = safeDate(email.fecha);

    card.innerHTML = `
      <div class="email-subject">${subject}</div>
      <div class="email-meta">${from}</div>
      <div class="email-meta">${date}</div>
    `;

    card.addEventListener("click", () => selectEmail(email));
    nodes.emailList.appendChild(card);
  });
}

function fillDetails(email) {
  nodes.detailSubject.textContent = email.asunto || "(sin asunto)";
  nodes.detailDate.textContent = safeDate(email.fecha || "");
  nodes.detailSender.textContent = email.remitente || "";
  nodes.detailSenderMail.textContent = email.remitente_email || "";
  nodes.detailAttachments.textContent = String((email.adjuntos || []).length);
  nodes.detailBody.textContent = email.cuerpo || "(sin contenido)";

  nodes.subjectInput.value = `RE: ${email.asunto || ""}`;
  nodes.toInput.value = email.remitente_email || "";

  nodes.emptyState.classList.add("hidden");
  nodes.detailCard.classList.remove("hidden");
  nodes.generateBtn.disabled = false;
}

async function loadInbox() {
  try {
    const query = nodes.searchInput.value.trim();
    const maxItems = Number(nodes.maxItemsSelect.value || 32);
    const params = new URLSearchParams({ max_items: String(maxItems) });
    if (query) params.set("query", query);
    if (state.mailboxId) params.set("mailbox_id", state.mailboxId);

    state.emails = await request(`/api/inbox?${params.toString()}`);
    renderEmailList();

    if (!state.emails.length) {
      showToast("No hay correos para mostrar");
    }
  } catch (error) {
    showToast(error.message);
  }
}

async function selectEmail(email) {
  try {
    const params = new URLSearchParams({
      email_id: email.id,
      changekey: email.changekey,
    });
    if (state.mailboxId) params.set("mailbox_id", state.mailboxId);

    const detail = await request(`/api/email?${params.toString()}`);
    state.selected = detail;
    renderEmailList();
    fillDetails(detail);
  } catch (error) {
    showToast(error.message);
  }
}

async function generateDraft() {
  if (!state.selected) return;
  try {
    nodes.generateBtn.disabled = true;
    nodes.generateBtn.textContent = "Generando...";

    const payload = {
      remitente: state.selected.remitente || "",
      asunto: state.selected.asunto || "",
      fecha: state.selected.fecha || "",
      cuerpo: state.selected.cuerpo || "",
      instrucciones: nodes.instructionsInput.value.trim(),
    };

    const result = await request("/api/generate", {
      method: "POST",
      body: JSON.stringify(payload),
    });

    nodes.draftTextarea.value = result.text || "";
    showToast("Borrador generado");
  } catch (error) {
    showToast(error.message);
  } finally {
    nodes.generateBtn.disabled = false;
    nodes.generateBtn.textContent = "Generar borrador";
  }
}

async function saveDraft() {
  if (!state.selected) return;
  const payload = {
    destinatario: nodes.toInput.value.trim(),
    asunto: nodes.subjectInput.value.trim(),
    cuerpo: nodes.draftTextarea.value.trim(),
    en_respuesta_a_id: state.selected.id,
    mailbox_id: state.mailboxId,
  };

  if (!payload.destinatario || !payload.asunto || !payload.cuerpo) {
    showToast("Completa destinatario, asunto y cuerpo");
    return;
  }

  try {
    await request("/api/draft", { method: "POST", body: JSON.stringify(payload) });
    showToast("Borrador guardado en Exchange");
  } catch (error) {
    showToast(error.message);
  }
}

async function sendMail() {
  if (!state.selected) return;

  const confirmed = window.confirm("Se enviara el correo ahora. Quieres continuar?");
  if (!confirmed) return;

  const payload = {
    destinatario: nodes.toInput.value.trim(),
    asunto: nodes.subjectInput.value.trim(),
    cuerpo: nodes.draftTextarea.value.trim(),
    mailbox_id: state.mailboxId,
  };

  if (!payload.destinatario || !payload.asunto || !payload.cuerpo) {
    showToast("Completa destinatario, asunto y cuerpo");
    return;
  }

  try {
    await request("/api/send", { method: "POST", body: JSON.stringify(payload) });
    showToast("Correo enviado correctamente");
  } catch (error) {
    showToast(error.message);
  }
}

nodes.refreshBtn.addEventListener("click", loadInbox);
nodes.searchInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter") loadInbox();
});
nodes.maxItemsSelect.addEventListener("change", loadInbox);
nodes.mailboxSelect.addEventListener("change", async () => {
  state.mailboxId = nodes.mailboxSelect.value || null;
  state.selected = null;
  nodes.detailCard.classList.add("hidden");
  nodes.emptyState.classList.remove("hidden");
  await loadMailboxContext();
  await loadInbox();
});
nodes.generateBtn.addEventListener("click", generateDraft);
nodes.saveDraftBtn.addEventListener("click", saveDraft);
nodes.sendBtn.addEventListener("click", sendMail);

async function initializeApp() {
  await loadMailboxes();
  await loadMailboxContext();
  await loadInbox();
  await checkAiStatus();
}

initializeApp();
