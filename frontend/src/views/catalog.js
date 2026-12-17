import {state, main, nav, esc, button} from "../state.js"

export function welcome() {
  nav.innerHTML = button("Регистрация","register","","light")
  main.innerHTML = `<section class="welcome">
    <div class="hero"><small>ПОДКАСТЫ • ДЕМО</small><h1>Поймайте<br>свою волну</h1>
    <p>Выберите роль, чтобы попробовать платформу без регистрации.</p>
    <div class="row">${button("Я слушатель →","listener")}${button("Я автор →","author","","white")}</div>
    <div class="wave">${Array.from({length:48},(_,i)=>`<b style="height:${12+Math.abs(Math.sin(i*.22)*Math.cos(i*.41))*85}%"></b>`).join("")}</div></div>
    <form id="login"><h2>Вход</h2>${credentials()}
    <button>Войти</button>${button("Создать аккаунт","register","","light")}</form></section>`
}

export function credentials() {
  return `<label>Логин<input name="username" required pattern="[a-zA-Z0-9_]{3,30}" placeholder="От 3 букв латиницей, цифры или _"></label>
    <label>Пароль<input name="password" type="password" minlength="8" maxlength="128" required placeholder="Минимум 8 символов"></label>`
}

function card(show) {
  const sub = state.subscriptions.some(s=>s.podcast_id===show.id)
  return `<article>
    <div class="cover c${show.id%3}"><span>${esc(show.category)}</span><b>${esc(show.title)}</b></div>
    <section><small>@${esc(show.author)} ${sub?" • Вы подписаны":""}</small>
    <p>${esc(show.description)}</p><div class="stats">${stats(show)}</div>
    ${button("Эпизоды →","open",show.id)}</section></article>`
}

export function stats(show) {
  return `★ ${show.average ?? "—"} (${show.votes}) · Подписчики ${show.subscribers}${show.income===null?"":" · Монеты "+show.income}`
}

export function catalog() {
  const {user,filter,shows,subscriptions} = state
  const author = user.role==="author"
  nav.innerHTML = `<small>${author?"Автор":"Слушатель"} · ${esc(user.username)}</small>${button("Выйти","logout","","light")}`
  const visible = shows.filter(s=>author ? s.author_id===user.id :
    !filter || subscriptions.some(row=>row.podcast_id===s.id))
  const action = author ? button("+ Подкаст","new") :
    button(filter?"Все подкасты":"Мои подписки","filter","","light")
  main.innerHTML = `<div class="heading"><h1>${author?"Моя студия":filter?"Мои подписки":"Подкасты"}</h1>${action}</div>
    <div class="grid">${visible.map(card).join("") || "<p>Здесь пока пусто.</p>"}</div>`
}

function controls(show) {
  if (state.user.role==="author") return `<div class="row">
    ${button("+ Эпизод","add")}${button("Изменить","edit","","light")}${button("Удалить подкаст","delete","","danger")}</div>`
  const sub = state.subscriptions.find(s=>s.podcast_id===show.id)
  const rating = state.ratings.find(s=>s.podcast_id===show.id)
  return `<div class="row">${button(sub?"Отписаться":"Подписаться","subscribe",sub?.id)}
    ${button("Поддержать автора","donate","","light")}</div>
    <div class="row">Ваша оценка <div class="stars">${[1,2,3,4,5].map(i=>
      button("★","rate",i,i<=rating?.score?"gold":"")).join("")}</div>
    ${rating?button("Снять","unrate",rating.id,"light"):""}</div>`
}

function track(item) {
  return `<section class="track"><h3>${esc(item.title)}</h3>
    <audio controls preload="none" src="${esc(item.audio_url)}"></audio>
    ${state.user.role==="author"?button("Изменить","track",item.id,"light")+button("Удалить","remove",item.id,"danger"):""}</section>`
}

export function details(show, episodes) {
  main.innerHTML = `${button("← Назад","back","","light")}
    <h1>${esc(show.title)}</h1><p>${esc(show.description)}</p>
    <div id="actions"></div><h2>Эпизоды · ${episodes.length}</h2>
    ${episodes.map(track).join("")||"<p>Эпизодов пока нет.</p>"}`
  refreshActions(show)
}

export function refreshActions(show) {
  document.querySelector("#actions").innerHTML = `<div class="stats">${stats(show)}</div>${controls(show)}`
}
