export const state = {user:null, shows:[], subscriptions:[], ratings:[], filter:false}
export const esc = value => String(value ?? "").replaceAll("&","&amp;")
  .replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;")
export const main = document.querySelector("main")
export const nav = document.querySelector("nav")
export const modal = document.querySelector("dialog")
export function button(text, action, id="", style="") {
  return `<button type="button" class="${style}" data-action="${action}" data-id="${id}">${text}</button>`
}
