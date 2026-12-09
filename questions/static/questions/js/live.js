const list = document.getElementById("answer-list");
const {question, page, port, token, card} = list.dataset;
const protocol = location.protocol === "https:" ? "wss" : "ws";
const client = new Centrifuge(protocol + "://" + location.hostname + ":" + port + "/connection/websocket", {
  getToken: async () => {
    const response = await fetch(token);
    if (!response.ok) throw new Error("Нет токена");
    return (await response.json()).token;
  },
});
const channel = client.newSubscription("question:" + question);
const seen = new Set();
channel.on("publication", async ({data}) => {
  const id = data.id;
  if (!Number.isSafeInteger(id) || seen.has(id) || document.getElementById("answer-" + id)) return;
  seen.add(id);
  if (page !== "1") {
    alert("На вопрос поступил новый ответ.");
  } else {
    try {
      const response = await fetch(card.replace(/0\/$/, id + "/"));
      if (!response.ok) throw new Error();
      const html = await response.text();
      document.getElementById("no-answers")?.remove();
      list.insertAdjacentHTML("beforeend", html);
    } catch {
      seen.delete(id);
      showActionError("Не удалось загрузить ответ. Обновите страницу.");
      return;
    }
  }
  const summary = document.querySelector("#answers > p.small");
  if (summary) {
    const reload = document.createElement("a");
    reload.href = location.href.split("#")[0];
    reload.textContent = "Обновить страницы ответов";
    summary.replaceChildren(reload);
  }
  document.querySelectorAll("[data-count]").forEach(el => el.textContent = Number(el.textContent) + 1);
});
channel.subscribe();
client.connect();
