// Talks to the backend through relative /api/ URLs, proxied by Nginx.
const form = document.getElementById("post-form");
const list = document.getElementById("messages");
const errorEl = document.getElementById("error");

function renderMessages(messages) {
  list.replaceChildren();
  for (const m of messages) {
    const li = document.createElement("li");

    const meta = document.createElement("div");
    meta.className = "meta";
    // textContent (never innerHTML) so message text can't inject HTML.
    meta.textContent = `${m.author} · ${new Date(m.created_at).toLocaleString()}`;

    const body = document.createElement("p");
    body.className = "body";
    body.textContent = m.body;

    li.append(meta, body);
    list.append(li);
  }
}

async function loadMessages() {
  try {
    const res = await fetch("/api/messages");
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    renderMessages(await res.json());
  } catch (err) {
    errorEl.textContent = `Could not load messages (${err.message}).`;
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault(); // no full page reload
  errorEl.textContent = "";

  const payload = {
    author: form.author.value.trim(),
    body: form.body.value.trim(),
  };

  try {
    const res = await fetch("/api/messages", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw new Error(data.error || `HTTP ${res.status}`);
    }
    form.body.value = ""; // keep the name for the next post
    await loadMessages();
  } catch (err) {
    errorEl.textContent = `Could not post message (${err.message}).`;
  }
});

loadMessages();
