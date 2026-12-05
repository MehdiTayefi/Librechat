const form = document.querySelector("#chat");
const questionInput = document.querySelector("#question");
const send = document.querySelector("#send");
const statusMessage = document.querySelector("#status");
const messages = document.querySelector("#messages");

function addMessage(label, text, className = "") {
  const article = document.createElement("article");
  article.className = className;
  const author = document.createElement("strong");
  const body = document.createElement("p");
  author.textContent = label;
  body.textContent = text;
  article.append(author, body);
  messages.append(article);
  return article;
}

function addCommand(article, command) {
  const block = document.createElement("pre");
  block.dir = "ltr";
  block.textContent = command;

  const copy = document.createElement("button");
  copy.type = "button";
  copy.textContent = "کپی دستور";
  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(command);
      copy.textContent = "کپی شد";
    } catch {
      copy.textContent = "کپی نشد";
    }
  });

  article.append(block, copy);
}

function addSources(article, sources) {
  if (!sources.length) return;

  const label = document.createElement("p");
  label.textContent = "منابع";
  const list = document.createElement("ol");

  for (const source of sources) {
    const item = document.createElement("li");
    const title = source.title + (source.page == null ? "" : "، صفحهٔ " + source.page);
    item.textContent = title;

    if (typeof source.url === "string" && /^https?:\/\//i.test(source.url)) {
      const link = document.createElement("a");
      link.href = source.url;
      link.textContent = title;
      item.replaceChildren(link);
    }

    list.append(item);
  }

  article.append(label, list);
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const question = questionInput.value.trim();
  if (!question || send.disabled) return;

  addMessage("شما", question, "user");
  questionInput.value = "";
  send.disabled = true;
  statusMessage.textContent = "در حال جست‌وجو در منابع…";

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });

    const data = await response.json().catch(() => null);
    if (!response.ok || typeof data?.answer !== "string") {
      throw new Error(typeof data?.detail === "string"
        ? data.detail : "دریافت پاسخ ناموفق بود. دوباره امتحان کن.");
    }

    const article = addMessage("LibreChat", data.answer);
    if (data.command) addCommand(article, data.command);
    addSources(article, data.sources ?? []);
    statusMessage.textContent = "";
  } catch (error) {
    statusMessage.textContent = error instanceof TypeError
      ? "ارتباط با سرور برقرار نشد." : error.message;
    if (!questionInput.value) questionInput.value = question;
  } finally {
    send.disabled = false;
    questionInput.focus();
  }
});
