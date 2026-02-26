const form = document.getElementById("chat-form");
const input = document.getElementById("message-input");
const messages = document.getElementById("chat-messages");

const SESSION_KEY = "ingebot_session_id";

function getSessionId() {
  return localStorage.getItem(SESSION_KEY);
}

function setSessionId(sessionId) {
  if (sessionId) {
    localStorage.setItem(SESSION_KEY, sessionId);
  }
}

function scrollToBottom() {
  messages.scrollTop = messages.scrollHeight;
}

function appendMessage(role, text, links = [], handoff = null) {
  const wrapper = document.createElement("div");
  wrapper.className = `message ${role}`;

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text || "";
  wrapper.appendChild(bubble);

  if (role === "bot" && Array.isArray(links) && links.length > 0) {
    const linksWrap = document.createElement("div");
    linksWrap.style.marginTop = "8px";

    const list = document.createElement("ul");
    list.style.margin = "0";
    list.style.paddingLeft = "18px";

    links.forEach((url) => {
      const li = document.createElement("li");
      const a = document.createElement("a");
      a.href = url;
      a.textContent = url;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      li.appendChild(a);
      list.appendChild(li);
    });

    linksWrap.appendChild(list);
    bubble.appendChild(linksWrap);
  }

  if (role === "bot" && handoff) {
    const contact = document.createElement("div");
    contact.style.marginTop = "8px";
    contact.style.fontSize = "0.9rem";
    contact.style.opacity = "0.9";
    contact.textContent = `Contacto: ${handoff}`;
    bubble.appendChild(contact);
  }

  messages.appendChild(wrapper);
  scrollToBottom();
}

async function sendMessage(message) {
  const payload = {
    message,
    session_id: getSessionId(),
  };

  const res = await fetch("/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }

  const data = await res.json();
  setSessionId(data.session_id);
  appendMessage("bot", data.reply || "", data.links || [], data.handoff || null);
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const text = input.value.trim();
  if (!text) return;

  appendMessage("user", text);
  input.value = "";
  input.focus();

  try {
    await sendMessage(text);
  } catch (error) {
    appendMessage("bot", "Error: no se pudo conectar con el servidor.");
  }
});

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

scrollToBottom();
