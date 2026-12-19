// The whole web viewer in one go:  node web/make.mjs draft|final [options of export.py ...]
// Blender builds, photographs and bakes the house (export.py); then the data are packed and the page
// bundled. With --pack as the only option, Blender is left out and the last raw data are used.
// Needs nobody beside it: a step that breaks off is taken up again where it stopped, up to TRIES times,
// and the page is packed after each step, so that there is always something to open. --resume goes on
// with an earlier run; --resume --again --only geometry measures the kept house anew, its panoramas staying.
import { spawnSync } from 'node:child_process'
import { existsSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const TRIES = 8
const here = dirname(fileURLToPath(import.meta.url)), studio = join(here, '..')
const [quality, ...rest] = process.argv.slice(2)
if (!['draft', 'final'].includes(quality)) throw new Error('say draft or final')
const blender = process.env.BLENDER ?? 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
const target = join(studio, 'out', 'web-' + quality)
const raw = join(studio, 'out', 'web-raw', quality)
const run = (what, args) => spawnSync(what, args, { stdio: 'inherit', cwd: studio }).status ?? 1
const say = (...a) => console.log('[make %s]', new Date().toLocaleTimeString('sv'), ...a)
function pack() {
  for (const [file, ...args] of [['pack.mjs', quality, target], ['build.mjs', target]]) {
    const status = run(process.execPath, [join(here, file), ...args])
    if (status) process.exit(status)
  }
}
if (!rest.includes('--pack')) {
  if (!existsSync(blender)) throw new Error('Blender is not at ' + blender + '; set BLENDER')
  const take = (name) => {
    const i = rest.indexOf(name)
    return i < 0 ? null : rest.splice(i, 2)[1]
  }
  const lights = take('--lights') ?? (quality === 'final' ? 'day,dusk' : 'day')
  const only = (take('--only') ?? 'geometry,panos,light,probes,backdrop').split(',')
  let resume = rest.includes('--resume')
  const options = rest.filter((o) => o !== '--resume')
  // A step at a time, each in a Blender of its own: the panoramas, which matter most, before the baked light.
  for (const step of ['geometry', 'panos', 'light', 'probes', 'backdrop'].filter((s) => only.includes(s))) {
    for (let n = 1; ; n++) {
      say(step, n > 1 ? `again (${n})` : '')
      const start = Date.now()
      const status = run(blender, ['-b', '--factory-startup', '--python-exit-code', '1', '-P', join(studio, 'export.py'), '--',
        '--' + quality, '--lights', lights, '--only', step, ...options, ...(resume ? ['--resume'] : [])])
      say(step, status ? `broke off (${status})` : 'done', 'after', Math.round((Date.now() - start) / 6000) / 10, 'min')
      if (!status) break
      if (n === TRIES || status === 3) process.exit(status) // 3: the time given with --minutes is up
      if (existsSync(join(raw, 'house.blend'))) resume = true
      spawnSync(process.execPath, ['-e', 'setTimeout(() => {}, 20000)']) // the card takes a moment to clear
    }
    resume = true
    if (step === 'panos') pack()
  }
}
pack()
say('ready:', join(target, 'index.html'))
