// One slide of the presentation. PowerPoint opens this page inside the slide (a content add-in); which slide it is stands
// in the add-in's settings ("leg"). In the slide show the drone flies from the last stop to this one and stays there;
// while the slides are edited only a photograph is shown. In a plain browser: slide.html?leg=4
// PowerPoint opens the next slide's page beforehand, unseen, and keeps those that have been: so each one asks which slide
// is on, waits at the last stop until it is its own, and lets go of the house when it has been left.
(() => {
  const STOPS = window.STOPS, $ = (s) => document.querySelector(s)
  const asked = new URLSearchParams(location.search)
  const store = { get light() { try { return localStorage.light } catch { return 'day' } }, set light(v) { try { localStorage.light = v } catch { /* private window */ } } }
  let light = store.light === 'dusk' ? 'dusk' : 'day'
  let leg = 1, office = false, begun = false
  let here = !window.Office, on = 0, back = false // is this slide on; the stop of the one that is (0: another slide); come to from a later one
  const picture = (n) => `slide/${String(n).padStart(2, '0')}-${light}.jpg`

  const ask = (f) => new Promise((done) => { setTimeout(done, 3000, null); f((r) => done(r.status === 'succeeded' ? r.value : null)) })
  async function where(view) {
    if (view === 'edit') return (here = back = false), (on = 0), (window.name = '')
    const slide = (await ask((f) => Office.context.document.getSelectedDataAsync(Office.CoercionType.SlideRange, f)))?.slides?.[0]
    const was = here, before = on
    // Its title tells which one it is, also after slides have been put in between; else its number does.
    if (slide) on = STOPS.findIndex(([room]) => room === slide.title?.trim()) + 1 || (slide.id >= 256 && slide.id < 256 + STOPS.length && slide.id - 255) || 0
    here = slide ? on === leg : true // an Office that cannot tell: as if it were
    if (here && !was) back = before > leg
    if (was && !here && begun) {
      window.name = 'left'
      setTimeout(() => here || location.reload(), 1500) // after the slides have changed over
    }
  }
  async function host() {
    if (!window.Office?.onReady) return 'read'
    const there = await Promise.race([Office.onReady(), new Promise((r) => setTimeout(r, 4000))])
    if (!there?.host) return 'read'
    office = true
    const doc = Office.context.document
    leg = +doc.settings.get('leg') || 1
    const view = async () => (await ask((f) => doc.getActiveViewAsync(f))) ?? 'read'
    let was = await view()
    await where(was)
    const again = async () => {
      const now = await view()
      await where(now)
      if (now !== was) show((was = now))
      setTimeout(again, 250)
    }
    setTimeout(again, 250) // asking needs fewer rights than being told
    return was
  }

  function name() {
    const [room, , line] = STOPS[leg - 1]
    $('#room small').textContent = `${leg} / ${STOPS.length}`
    $('#room strong').textContent = room
    $('#room p').textContent = line
    document.title = room + ', 깊은마당집'
  }

  // From slide to slide, also when the keys belong to this page because someone has dragged the view.
  function turn(step) {
    if (office) Office.context.document.goToByIdAsync(step > 0 ? Office.Index.Next : Office.Index.Previous, Office.GoToType.Index, () => {})
    else if (STOPS[leg - 1 + step]) location.search = '?leg=' + (leg + step)
  }
  const KEYS = { ArrowRight: 1, ArrowDown: 1, PageDown: 1, Space: 1, Enter: 1, KeyN: 1, ArrowLeft: -1, ArrowUp: -1, PageUp: -1, Backspace: -1, KeyP: -1 }
  addEventListener('keydown', (e) => {
    const step = KEYS[e.code]
    if (!step || e.ctrlKey || e.altKey || e.metaKey || (e.target.closest?.('button') && (e.code === 'Space' || e.code === 'Enter'))) return
    e.preventDefault()
    e.stopImmediatePropagation()
    if (!e.repeat) turn(step)
  }, true)
  $('#back').onclick = () => turn(-1)
  $('#on').onclick = () => turn(1)

  const script = (src) => new Promise((done, fail) => document.body.append(Object.assign(document.createElement('script'), { src, async: false, onload: done, onerror: fail })))
  const until = (f) => new Promise((done) => { const look = () => (f() ? done() : setTimeout(look, 60)); look() })

  async function show(view) {
    const still = $('#still')
    if (view === 'edit') {
      if (begun) return location.reload() // lets go of the house
      document.body.dataset.edit = ''
      still.src = picture(leg)
      return
    }
    delete document.body.dataset.edit
    if (begun) return
    begun = true
    const been = window.name === 'left' // and will be come back to, rather than flown to
    still.src = picture(been && on !== leg - 1 ? leg : Math.max(1, leg - 1))
    await until(() => here || on === leg - 1) // pages of an earlier show are still there: only this slide and the next one load the house
    if (document.visibilityState === 'hidden') await new Promise((r) => document.addEventListener('visibilitychange', r, { once: true }))
    const from = STOPS[Math.max(0, leg - 2)][1], to = STOPS[leg - 1][1]
    try {
      location.hash = '#flight'
      await script('data/house.js')
      await script('app.js')
      await until(() => document.documentElement.dataset.ready)
      const { drone, fly, seek, setLight, house } = VIEW
      await until(() => house().model?.lit)
      const stay = () => (fly(false), seek(here && back ? to : from))
      stay()
      const hold = setInterval(() => drone.on && stay(), 30) // the page itself would set off at once
      await until(() => here)
      light = store.light === 'dusk' ? 'dusk' : 'day' // perhaps changed since on the slide before
      if (light !== house().model.lit) {
        setLight(light)
        await until(() => house().model.lit === light)
      }
      stay()
      await new Promise((r) => setTimeout(r, 350))
      still.classList.add('off')
      await new Promise((r) => setTimeout(r, 450))
      clearInterval(hold)
      window.name = ''
      $('#hours').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) store.light = light = b.dataset.light })
      document.documentElement.dataset.there = ''
      if (back) document.documentElement.dataset.there = leg
      // Windows with its effects turned off asks for less motion; here the flight is what the slide is for.
      if (back || to === from) return seek(to)
      const faster = Math.min(1.5, Math.max(1, (to - from) / 9)) // no leg keeps the room waiting
      fly(true)
      let last = performance.now()
      const step = (now) => {
        drone.t = Math.min(to, drone.t + Math.min(0.1, (now - last) / 1000) * (faster - 1))
        last = now
        if (drone.t < to - 0.02 && drone.on) return requestAnimationFrame(step)
        fly(false)
        if (drone.t >= to - 0.02) seek(to)
        document.documentElement.dataset.there = leg
      }
      requestAnimationFrame(step)
    } catch (e) {
      console.warn(e) // no house: the photograph of the room itself
      still.src = picture(leg)
      still.classList.remove('off')
    }
  }
  // A slide that is left gives its memory back; shown again, it flies again.
  document.addEventListener('visibilitychange', () => document.visibilityState === 'hidden' && begun && office && location.reload())

  leg = Math.min(STOPS.length, Math.max(1, +asked.get('leg') || 1))
  host().then((view) => {
    leg = Math.min(STOPS.length, Math.max(1, leg))
    name()
    show(view)
  })
})()
