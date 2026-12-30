// Sample both sides of a height change on the same paused Fluent menu.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const {chromium} = require('playwright-core')
const {capture, settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
const corners = process.argv.includes('--corners')
const widths = corners ? [320,372,370,320,374,370,372] : Array(7).fill(560)
const code = require('esbuild').buildSync({
  entryPoints:['menu_popup_edges.jsx'], bundle:true, write:false
}).outputFiles[0].text

async function sample(page, button, width, height, ms) {
  const values = await page.evaluate(async button=>{
    const panel = tracks[0].effect.target
    const box = node=>{
      const {x,y,width,height} = node.getBoundingClientRect()
      return [x,y,width,height]
    }
    const frames = []
    for (let i=0; i<7; i++) {
      await new Promise(done=>requestAnimationFrame(done))
      if (i<2) continue
      if (!panel.isConnected || tracks.length!==2 ||
          !tracks.every(a=>a.effect.target===panel && a.playState==='paused' && panel.getAnimations().includes(a))) {
        throw Error('Menu or animation was replaced')
      }
      const css = getComputedStyle(panel)
      const slots = panel.querySelectorAll('.fui-MenuItem__content,.fui-MenuItem__secondaryContent')
      const labels = Array.from(slots,node=>{
        const range = document.createRange()
        range.selectNodeContents(node)
        return {label:node.textContent, box:box(node), text:box(range)}
      })
      frames.push({width:innerWidth, height:innerHeight, anchor:box(button), panel:box(panel), labels,
        placement:panel.dataset.popperPlacement, dir:css.direction, local:getComputedStyle(button).direction,
        focus:document.activeElement.textContent, time:tracks.map(a=>a.currentTime),
        axis:['x','y'].map(axis=>css.getPropertyValue('--fui-positioning-slide-direction-'+axis).trim()),
        opacity:Number(css.opacity)})
    }
    return frames
  },button)
  const [first,...rest] = values
  for (const item of rest) assert.deepEqual(item,first)
  assert.equal(first.width,width)
  assert.equal(first.height,height)
  assert.equal(first.focus,'مشاركة')
  assert.deepEqual(first.time,[ms,ms])
  assert.deepEqual(first.labels.map(row=>row.label),['مشاركة','שינוי שם','F2','Delete'])
  const align = corners && width<372 ? 'end' : 'start'
  assert.equal(first.placement,(height===240 ? 'top-' : 'bottom-')+align)
  assert.deepEqual(first.axis,['0px',height===240 ? '1px' : '-1px'])
  return first
}

async function observe(page, root, key, initial, rtl, dark, motion) {
  await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
  await page.evaluate(dark=>{window.dark=dark},dark)
  await page.addScriptTag({content:code})
  await page.waitForSelector('.fui-MenuButton')
  // Reuse the first row of the edge fixture, changing only the outer layout.
  await page.evaluate(corners=>{
    const container = document.querySelector('#app > .fui-FluentProvider')
    container.style.padding = corners ? '144px 0 0' : '144px 96px 0'
    if (corners) Object.assign(container.firstElementChild.style,
      {flexDirection:'row-reverse',justifyContent:'center',gap:'96px'})
    container.lastElementChild.style.display = 'none'
  },corners)
  const setup = rtl ? ['Tab','Tab'] : ['Tab']
  for (const k of setup) await page.keyboard.press(k)
  const button = await page.$(':focus')
  assert.equal(await button.textContent(),'Actions')
  await settle(page)
  await page.evaluate(()=>{
    const animate = Element.prototype.animate
    window.tracks = []
    Element.prototype.animate = function (frames,options) {
      const a = animate.call(this,frames,options)
      if (this.classList.contains('fui-MenuPopover')) {
        a.pause()
        a.currentTime=0
        tracks.push(a)
      }
      return a
    }
  })
  await page.keyboard.press('Enter')
  await page.waitForFunction(()=>tracks.length===2 && document.activeElement.textContent==='مشاركة')
  const timing = await page.evaluate(async ()=>{
    await Promise.allSettled(document.getAnimations().filter(a=>!tracks.includes(a)).map(a=>a.finished))
    return tracks.map(a=>a.effect.getTiming())
  })
  const states = []
  let height = initial
  let size = 0
  for (const ms of motion==='reduce' ? [0,1] : [0,50,100,200,300,400]) {
    await page.evaluate(ms=>tracks.forEach(a=>a.currentTime=ms),ms)
    for (const stage of ['before','after']) {
      if (stage==='after') {
        height = height===240 ? 336 : 240
        await page.setViewportSize({width:widths[++size],height})
      }
      const state = await sample(page,button,widths[size],height,ms)
      if (stage==='after') assert.equal(state.opacity,states.at(-1).opacity)
      const hashes = await capture(page,root+'/'+key+'-'+stage+'-'+ms+'.png',
        {frozen:true,store:root+'/frames'})
      assert.deepEqual(await sample(page,button,widths[size],height,ms),state)
      states.push({...state,ms,stage,hashes})
    }
  }
  await page.evaluate(()=>tracks.forEach(a=>a.finish()))
  await page.keyboard.press('Escape')
  await page.waitForFunction(b=>document.activeElement===b && !document.querySelector('.fui-MenuPopover'),button)
  return {setup,timing,states}
}

async function main() {
  assert.equal(version,'9.75.0')
  const root = fs.mkdtempSync('../../target/rust/menu-root-'+(corners?'corners':'transition')+'-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2])
    for (const motion of ['no-preference','reduce']) for (const dir of ['ltr','rtl'])
    for (const initial of [336,240]) {
      const key = [theme,scale,motion,dir,initial].join('-')
      for (let attempt=1; attempt<=6; attempt++) {
        const page = await browser.newPage({offline:true,deviceScaleFactor:scale,
          viewport:{width:widths[0],height:initial},reducedMotion:motion})
        try {
          page.setDefaultTimeout(6000)
          const data = await observe(page,root,key,initial,dir==='rtl',theme==='dark',motion)
          fs.writeFileSync(root+'/'+key+'.json',
            JSON.stringify({version,chrome:browser.version(),theme,scale,motion,dir,initial,...data},null,2))
          console.log(key,attempt)
          break
        } catch (e) {
          if (attempt===6 || !e.message.startsWith('Unstable Web capture:')) throw e
        } finally { await page.close() }
      }
    }
  } finally { await browser.close() }
}
main().catch(e=>{console.error(e);process.exitCode=1})
