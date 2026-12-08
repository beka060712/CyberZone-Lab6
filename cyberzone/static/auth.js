"use strict";

const form = document.querySelector(".access-form");
if (form) {
  const reveal = form.querySelector(".access-reveal");
  const toggle = reveal.querySelector("input");
  const passwords = form.querySelectorAll('input[type="password"]');
  reveal.hidden = false;
  toggle.addEventListener("change", () => {
    passwords.forEach(input => { input.type = toggle.checked ? "text" : "password"; });
  });
}
