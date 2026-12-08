"use strict";

const lobby = document.querySelector("[data-live-url]");
if (lobby) {
  let loading = false;
  async function refreshFloor() {
    if (document.hidden || loading) return;
    loading = true;
    try {
      const response = await fetch(lobby.dataset.liveUrl, {cache: "no-store"});
      if (!response.ok) return;
      const data = await response.json();
      for (const node of lobby.querySelectorAll("[data-live]")) {
        node.textContent = data[node.dataset.live];
      }
      for (const node of lobby.querySelectorAll("[data-zone-free]")) {
        node.textContent = data.zones[node.dataset.zoneFree].free;
      }
      for (const node of lobby.querySelectorAll("[data-zone-total]")) {
        node.textContent = data.zones[node.dataset.zoneTotal].total;
      }
      for (const node of lobby.querySelectorAll("[data-zone-example]")) {
        const name = data.zones[node.dataset.zoneExample].example;
        node.textContent = name ? "Бос · " + name : "Бос орын жоқ";
      }
    } catch {
      // При потере связи оставляем последний снимок с временем обновления.
    } finally {
      loading = false;
    }
  }
  window.setInterval(refreshFloor, 30000);
  document.addEventListener("visibilitychange", refreshFloor);
}

const seatDialog = document.querySelector("#seat-dialog");
if (seatDialog && typeof seatDialog.showModal === "function") {
  const closeLink = seatDialog.querySelector(".modal-close");
  seatDialog.close();
  seatDialog.showModal();
  function closeSeat() {
    location.replace(closeLink.href);
  }
  seatDialog.addEventListener("cancel", event => {
    event.preventDefault();
    closeSeat();
  });
  seatDialog.addEventListener("click", event => {
    if (event.target !== seatDialog) return;
    const bounds = seatDialog.getBoundingClientRect();
    if (event.clientX < bounds.left || event.clientX > bounds.right ||
        event.clientY < bounds.top || event.clientY > bounds.bottom) closeSeat();
  });
}
