"use strict";

function dismissNotice(event) {
  event.currentTarget.closest(".notice").remove();
}
document.querySelectorAll("[data-dismiss]").forEach(button => button.addEventListener("click", dismissNotice));

const dialog = document.querySelector("#delete-dialog");
if (dialog) {
  document.querySelector("[data-open]").addEventListener("click", () => dialog.showModal());
  document.querySelector("[data-close]").addEventListener("click", () => dialog.close());
}

const booking = document.querySelector("#booking-form");
function refreshQuote() {
  const {pc, tariff, date, time} = booking.elements;
  const selectedPc = document.querySelector("#summary-pc");
  const selectedStart = document.querySelector("#summary-start");
  if (selectedPc) selectedPc.textContent = pc.value ? pc.selectedOptions[0].textContent : "Орынды таңдаңыз";
  if (selectedStart) {
    const day = date.value.split("-").reverse().join(".");
    selectedStart.textContent = date.value && time.value ? day + " · " + time.value : "Уақытты таңдаңыз";
  }
  const zone = pc.selectedOptions[0]?.dataset.zone;
  for (const item of tariff.options) {
    item.hidden = Boolean(item.value && zone && item.dataset.zone !== zone);
    item.disabled = item.hidden;
  }
  if (tariff.selectedOptions[0]?.disabled) tariff.value = "";
  const plan = tariff.selectedOptions[0]?.dataset;
  document.querySelector("#quote").textContent = plan?.price ? Number(plan.price).toLocaleString("kk-KZ") + " ₸" : "Тарифті таңдаңыз";
  let endText = "Уақытты таңдаңыз";
  if (plan?.minutes && date.value && time.value) {
    // Дата клуба считается в фиксированном часовом поясе, независимо от браузера.
    const end = new Date(Date.parse(date.value + "T" + time.value + ":00Z") + Number(plan.minutes) * 60000);
    if (!Number.isNaN(end.getTime())) endText = end.toLocaleString("kk-KZ", {timeZone:"UTC", dateStyle:"short", timeStyle:"short"});
  }
  document.querySelector("#ends").textContent = endText;
}
if (booking) {
  booking.addEventListener("input", refreshQuote);
  refreshQuote();
}

const filters = document.querySelector(".filters");
if (filters) {
  const advanced = filters.querySelector(".filter-more");
  if (advanced) {
    const mobile = window.matchMedia("(max-width: 720px)");
    function setFilterLayout() { advanced.open = !mobile.matches; }
    setFilterLayout();
    mobile.addEventListener("change", setFilterLayout);
  }
  const memory = filters.elements.memory;
  memory.addEventListener("input", () => document.querySelector("#ram-out").value = memory.value);
  let timer, pending;
  function filterCatalog() {
    clearTimeout(timer);
    pending?.abort();
    timer = setTimeout(async () => {
      pending = new AbortController();
      const url = new URL(filters.action || location.href);
      url.search = new URLSearchParams(new FormData(filters));
      try {
        const response = await fetch(url, {signal:pending.signal});
        if (!response.ok) return;
        const doc = new DOMParser().parseFromString(await response.text(), "text/html");
        document.querySelector("#results").replaceChildren(...doc.querySelector("#results").childNodes);
        history.replaceState(null, "", url);
      } catch (error) {
        if (error.name !== "AbortError") filters.requestSubmit();
      }
    }, 250);
  }
  filters.elements.q.addEventListener("input", filterCatalog);
  filters.addEventListener("change", filterCatalog);
}

// При явном уходе из изменённой формы даём пользователю сохранить ввод.
const guarded = document.querySelector("form[data-guard]");
if (guarded) {
  let dirty = false;
  guarded.addEventListener("input", event => { if (event.target.name) dirty = true; });
  guarded.addEventListener("submit", () => { dirty = false; });
  document.addEventListener("click", event => {
    const anchor = event.target.closest("a[href]");
    if (!dirty || !anchor || anchor.getAttribute("href").startsWith("#")) return;
    if (window.confirm("Енгізілген өзгерістер сақталмады. Беттен шығасыз ба?")) dirty = false;
    else event.preventDefault();
  });
  window.addEventListener("beforeunload", event => {
    if (dirty) { event.preventDefault(); event.returnValue = ""; }
  });
}