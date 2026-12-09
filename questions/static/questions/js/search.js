const input = document.getElementById("search");
const menu = document.getElementById("suggestions");
let timer, pending;
function closeMenu() {
  clearTimeout(timer);
  pending?.abort();
  menu.hidden = true;
}
input.addEventListener("input", () => {
  closeMenu();
  const q = input.value.trim();
  if (!q) return;
  timer = setTimeout(async () => {
    pending = new AbortController();
    const {signal} = pending;
    try {
      const response = await fetch(input.dataset.url + "?" + new URLSearchParams({q}), {signal});
      const {items} = await response.json();
      if (signal.aborted) return;
      menu.replaceChildren();
      for (const item of items) {
        const link = document.createElement("a");
        link.href = item.url;
        link.className = "list-group-item list-group-item-action text-break";
        link.textContent = item.title;
        menu.append(link);
      }
      menu.hidden = !items.length;
    } catch {
      if (!signal.aborted) menu.hidden = true;
    }
  }, 300);
});
document.addEventListener("click", e => { if (!input.form.contains(e.target)) closeMenu(); });
document.addEventListener("keydown", e => { if (e.key === "Escape") closeMenu(); });
