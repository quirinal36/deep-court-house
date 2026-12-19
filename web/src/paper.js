// The pages without 3D: photo album and guide. They work even where no 3D picture can be drawn.
import { HOUSE } from './data.js'

const $ = (s) => document.querySelector(s)
const $$ = (s) => [...document.querySelectorAll(s)]

// Marks the page that is open; returns whether it is one of these.
export function turnTo(mode) {
  document.body.dataset.mode = mode
  $$('#tabs button').forEach((b) => (b.dataset.mode === mode ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current')))
  const paper = mode === 'gallery' || mode === 'about'
  $('#paper').hidden = !paper
  $('#gallery').hidden = mode !== 'gallery'
  $('#about').hidden = mode !== 'about'
  $('#view').inert = paper
  $('#paper').scrollTop = 0
  return paper
}

// Only album and guide, with a word about the reason.
export function onlyPaper(reason) {
  for (const mode of ['tour', 'flight', 'walk', 'model']) $(`#tabs [data-mode=${mode}]`).hidden = true
  $$('#tabs button').forEach((b) => (b.onclick = () => turnTo(b.dataset.mode)))
  $('#home').onclick = (e) => e.preventDefault()
  $('#why').textContent = reason
  $('#why').hidden = false
  turnTo(HOUSE.gallery.length ? 'gallery' : 'about')
}

export function album() {
  const all = HOUSE.gallery
  $('#tabs [data-mode=gallery]').hidden = !all.length
  const photo = $('#photo'), img = photo.querySelector('img'), title = photo.querySelector('p')
  const file = (i) => `gallery/${all[(i + all.length) % all.length].id}.jpg`
  let at = 0
  // The old picture stays until the new one is there, then both picture and title change.
  async function show(i) {
    at = (i + all.length) % all.length
    const mine = at, next = new Image()
    next.src = file(at)
    if (!photo.open) {
      img.removeAttribute('src')
      title.textContent = all[at].title
      photo.showModal()
      photo.querySelector('.close').focus()
    }
    await next.decode().catch(() => {})
    if (at !== mine) return
    img.src = next.src
    img.alt = title.textContent = all[at].title
    for (const n of [1, -1]) new Image().src = file(at + n)
  }
  all.forEach((g, i) => {
    const b = document.createElement('button')
    b.innerHTML = `<img loading="lazy" alt="" src="gallery/${g.id}-s.jpg"><span></span>`
    b.lastChild.textContent = g.title
    b.onclick = () => show(i)
    $('.grid').append(b)
  })
  photo.querySelector('.prev').onclick = () => show(at - 1)
  photo.querySelector('.next').onclick = () => show(at + 1)
  photo.querySelector('.close').onclick = () => photo.close()
  photo.addEventListener('keydown', (e) => (e.key === 'ArrowLeft' ? show(at - 1) : e.key === 'ArrowRight' && show(at + 1)))
  let from = null
  img.addEventListener('pointerdown', (e) => e.isPrimary && (from = [e.clientX, e.clientY]))
  img.addEventListener('pointerup', (e) => {
    if (!from || !e.isPrimary) return
    const dx = e.clientX - from[0], dy = e.clientY - from[1]
    from = null
    if (Math.abs(dx) > 45 && Math.abs(dx) > 1.5 * Math.abs(dy)) show(at + (dx < 0 ? 1 : -1))
  })
  img.addEventListener('pointercancel', () => (from = null))
}
