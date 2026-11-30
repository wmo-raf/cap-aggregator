import "@/assets/main.css";

// Server-rendered public pages (base.html): design tokens, the header theme
// toggle and copy-to-clipboard buttons. The theme itself is applied pre-paint
// by includes/theme_boot.html.
const STORAGE_KEY = "capagg-theme";

function syncLabels() {
  const dark = document.documentElement.classList.contains("dark");
  document.querySelectorAll("[data-theme-label]").forEach((el) => {
    el.textContent = dark ? "Light" : "Dark";
  });
}

document.addEventListener("DOMContentLoaded", () => {
  syncLabels();
  document.querySelectorAll("[data-theme-toggle]").forEach((button) => {
    button.addEventListener("click", () => {
      const dark = document.documentElement.classList.toggle("dark");
      localStorage.setItem(STORAGE_KEY, dark ? "dark" : "light");
      syncLabels();
    });
  });
  // Copy buttons (integrations page): data-copy-target names the element
  // whose text is copied; the label confirms briefly, then reverts.
  document.querySelectorAll<HTMLButtonElement>("[data-copy-target]").forEach((button) => {
    const label = button.textContent;
    button.addEventListener("click", async () => {
      const target = document.getElementById(button.dataset.copyTarget ?? "");
      if (!target) return;
      try {
        await navigator.clipboard.writeText(target.textContent ?? "");
        button.textContent = "Copied";
      } catch {
        button.textContent = "Copy failed";
      }
      window.setTimeout(() => {
        button.textContent = label;
      }, 2000);
    });
  });
  // Homepage alert-list filtering lives in home.ts (it shares state with the
  // homepage map's severity/time controls).
});
