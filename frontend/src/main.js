import {api, login} from "./api.js"
import {state, modal, esc, button} from "./state.js"
import {catalog, welcome, details, refreshActions, credentials} from "./views/catalog.js"

let show, episodes, timer
const path = () => "podcasts/" + show.id
function toast(message) {
  const box = document.querySelector("#toast")
  box.textContent = message
  box.hidden = false
  clearTimeout(timer)
  timer = setTimeout(()=>box.hidden=true, 3500)
}

async function load() {
  state.shows = await api("podcasts")
  if (state.user.role==="listener") {
    state.subscriptions = await api("subscriptions")
    state.ratings = await api("ratings")
  }
}

async function start() {
  if (!sessionStorage.token) return welcome()
  state.user = await api("users/me")
  await load()
  catalog()
}

async function openShow(id) {
  show = state.shows.find(s=>s.id===id)
  episodes = await api(path()+"/episodes")
  details(show, episodes)
}

function form(title, fields, save) {
  modal.innerHTML = `<form><h2>${title}</h2>${fields}
    <div class="row"><button>Готово</button>${button("Отмена","cancel","","light")}</div>
    <output></output></form>`
  modal.querySelector("form").onsubmit = e=>{
    e.preventDefault()
    execute(async ()=>{
      await save(Object.fromEntries(new FormData(e.target)))
      modal.close()
    })
  }
  modal.showModal()
}

function register() {
  form("Регистрация", credentials()+`<label>Роль<select name="role">
    <option value="listener">Слушатель</option><option value="author">Автор</option></select></label>`,
    async data=>{
      await api("users","POST",data)
      await login(data.username,data.password)
      await start()
    })
}

function editShow(item={}) {
  form(item.id?"Изменить подкаст":"Новый подкаст",`
    <label>Название<input name="title" maxlength="120" value="${esc(item.title)}" required></label>
    <label>Категория<input name="category" maxlength="120" value="${esc(item.category)}" required></label>
    <label>Описание<textarea name="description" maxlength="600" required>${esc(item.description)}</textarea></label>`,
    async data=>{
      const saved = await api(item.id?path():"podcasts",item.id?"PUT":"POST",data)
      await load()
      await openShow(saved.id)
    })
}

function editTrack(item={}) {
  form(item.id?"Изменить эпизод":"Новый эпизод",`
    <label>Название<input name="title" maxlength="120" value="${esc(item.title)}" required></label>
    <label>Аудиофайл с компьютера
      <input type="file" name="file" accept=".mp3,.wav,audio/mpeg,audio/wav">
    </label>
    <small>MP3 или WAV до 200 МБ. ${item.id?"Выбранный файл заменит текущую запись.":""}</small>
    <label>Или прямая ссылка на аудио<input name="audio_url" placeholder="/audio/4.mp3 или https://…" value="${esc(item.audio_url)}" required></label>`,
    async ({title,file,audio_url})=>{
      const endpoint = item.id ? "episodes/"+item.id : path()+"/episodes"
      const method = item.id ? "PUT" : "POST"
      if (file.name) await upload(endpoint,method,title,file)
      else await api(endpoint,method,{title,audio_url:audio_url.trim()})
      await openShow(show.id)
    })
  const {file,audio_url} = modal.querySelector("form").elements
  file.onchange = ()=>{ audio_url.disabled = file.files.length > 0 }
}

async function upload(endpoint,method,title,file) {
  if (!file.size) throw Error("Выбран пустой файл")
  if (file.size > 200*1024*1024) throw Error("Размер файла превышает 200 МБ")
  const body = new FormData()
  body.append("file",file)
  body.append("title",title)
  const buttons = modal.querySelectorAll("button")
  const submit = buttons[0]
  modal.oncancel = event=>event.preventDefault()
  buttons.forEach(btn=>btn.disabled=true)
  submit.textContent = "Загружаем…"
  modal.querySelector("output").textContent = ""
  try {
    await api(endpoint+"/file",method,body)
  } finally {
    modal.oncancel = null
    buttons.forEach(btn=>btn.disabled=false)
    submit.textContent = "Готово"
  }
}

async function interact(name,id,data) {
  const url = id ? name+"/"+id : path()+"/"+name
  await api(url, id ? (data?"PUT":"DELETE") : "POST", data)
  await load()
  show = state.shows.find(s=>s.id===show.id)
  refreshActions(show)
}

function donate() {
  form("Поддержать автора",`<label>Монеты<input name="amount" type="number" min="1" max="10000" value="50" required></label>
    <small>Учебная операция. Деньги не списываются.</small>`,async data=>{
    await interact("donations",0,{amount:Number(data.amount)})
    toast("Отправлено монет: "+data.amount)
  })
}

const actions = {
  register, donate, cancel:()=>modal.close(), open:openShow,
  logout:()=>{sessionStorage.removeItem("token"); location.reload()},
  back:async()=>{await load(); catalog()},
  filter:()=>{state.filter=!state.filter; catalog()},
  new:()=>editShow(), edit:()=>editShow(show),
  add:()=>editTrack(), track:id=>editTrack(episodes.find(e=>e.id===id)),
  delete:async()=>{
    if (!confirm("Удалить подкаст со всеми эпизодами, подписками, оценками и донатами?")) return
    await api(path(),"DELETE")
    await actions.back()
  },
  remove:async id=>{
    if (!confirm("Удалить эпизод?")) return
    await api("episodes/"+id,"DELETE")
    await openShow(show.id)
  },
  subscribe:id=>interact("subscriptions",id,id?undefined:{}),
  rate:score=>interact("ratings",state.ratings.find(r=>r.podcast_id===show.id)?.id,{score}),
  unrate:id=>interact("ratings",id)
}

async function execute(task) {
  try { await task() }
  catch (error) {
    if (!sessionStorage.token) welcome()
    if (modal.open) modal.querySelector("output").textContent=error.message
    else toast(error.message)
  }
}

document.addEventListener("click",event=>{
  const btn = event.target.closest("[data-action]")
  if (!btn) return
  const {action,id} = btn.dataset
  execute(async()=>{
    if (["author","listener"].includes(action)) {
      await login(action,"podcast123")
      return start()
    }
    await actions[action](Number(id))
  })
})

document.addEventListener("submit",event=>{
  if (event.target.id!=="login") return
  event.preventDefault()
  const data = new FormData(event.target)
  execute(async()=>{
    await login(data.get("username"),data.get("password"))
    await start()
  })
})
execute(start)

