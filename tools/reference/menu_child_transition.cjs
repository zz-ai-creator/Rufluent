// Observe the live placement variables while both entry animations are paused.
// Run from tools/reference. Add --frames to record stable browser references.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const {chromium} = require('playwright-core')
const {mount, version, viewport} = require('./menu_popup_direction.cjs')
const {capture, settle} = require('./stable.cjs')

const title = 'إرسال نسخة من ملف المشروع إلى فريق العمل المشترك (2026)'
const subtitle = 'דוח שנתי (PDF 12)'
const near = (a, b) => assert(Math.abs(a-b) < 0.0001, `${a} != ${b}`)

async function measure(page, width, dir, ms) {
  const frames = await page.evaluate(async () => {
    const box = node => {
      const {x,y,width,height} = node.getBoundingClientRect()
      return [x,y,width,height]
    }
    const frames = []
    const [fade, slide] = window.tracks
    const panel = fade.effect.target
    for (let i=0; i<7; i++) {
      await new Promise(done => requestAnimationFrame(done))
      if (i<2) continue
      if (!panel.isConnected || slide.effect.target !== panel || tracks.length !== 2 ||
          !tracks.every(a => a.playState === 'paused' && panel.getAnimations().includes(a))) {
        throw Error('Child panel or paused animation was replaced')
      }
      const css = getComputedStyle(panel)
      const slots = '.fui-MenuItem__content,.fui-MenuItem__secondaryContent,.fui-MenuItem__subText'
      frames.push({
        width:innerWidth, side:panel.dataset.popperPlacement, dir:css.direction,
        time:tracks.map(a=>a.currentTime), focus:document.activeElement.textContent,
        axis:['x','y'].map(axis=>css.getPropertyValue('--fui-positioning-slide-direction-'+axis).trim()),
        opacity:Number(css.opacity), translate:css.translate, panel:box(panel),
        labels:Array.from(panel.querySelectorAll(slots), n=>({label:n.textContent, box:box(n)})),
      })
    }
    return frames
  })
  const f = frames[0]
  for (const next of frames.slice(1)) assert.deepEqual(next, f)
  assert.equal(f.width,width)
  assert.equal(f.dir,dir)
  assert.equal(f.focus,'Mail')
  assert.deepEqual(f.time,[ms,ms])
  assert.deepEqual(f.labels.map(n=>n.label), ['Mail',title+subtitle,subtitle,'F4'])
  // Settled origins from the long-child fixture at these three viewport sizes.
  const [side,x,y] = (dir==='ltr'
    ? {900:['right-start',535,109],720:['left-start',17,109],590:['top',166,-1]}
    : {900:['left-start',65,109],720:['right-start',403,109],590:['top',124,-1]})[width]
  assert.equal(f.side,side)
  const [dx,dy] = {'left-start':[1,0],'right-start':[-1,0],top:[0,1]}[side]
  assert.deepEqual(f.axis,[dx+'px',dy+'px'])
  const u = Math.cbrt(ms/400)
  const progress = u*u*(3-2*u)
  near(f.opacity,progress)
  const distance = 10*(1-progress)
  near(f.panel[0],x+dx*distance)
  near(f.panel[1],y+dy*distance)
  near(f.panel[2],300)
  near(f.panel[3],110)
  return f
}

async function record(page, root, key, frame, stage, ms) {
  const runs = await page.evaluate(()=>{
    const panel = tracks[0].effect.target
    const rect = ({x,y,width,height})=>({x,y,width,height})
    const walker = document.createTreeWalker(panel, NodeFilter.SHOW_TEXT)
    const runs = []
    for (let n=walker.nextNode(); n; n=walker.nextNode()) {
      const range = document.createRange()
      range.selectNodeContents(n)
      const css = getComputedStyle(n.parentElement)
      const fragments = Array.from(range.getClientRects(),rect)
      runs.push({text:n.data,lines:fragments.length,fragments,box:rect(range.getBoundingClientRect()),
        font:[css.fontSize,css.fontWeight,css.lineHeight].map(parseFloat)})
    }
    return runs
  })
  assert.deepEqual(runs.map(r=>r.text),['Mail',title,subtitle,'F4'])
  const hashes = await capture(page,root+'/'+key+'-'+stage+'-'+ms+'.png',
    {frozen:true,store:root+'/frames'})
  assert.deepEqual(await measure(page,frame.width,frame.dir,ms),frame)
  return {...frame,stage,ms,runs,hashes}
}

async function observe(page, mode, widths, theme, root, key) {
  const setup = await mount(page,mode,theme==='dark',{longChild:true})
  await page.keyboard.press('Enter')
  await page.waitForFunction(()=>document.activeElement.textContent==='Share')
  await settle(page)
  await page.evaluate(()=>{
    const original = Element.prototype.animate
    window.tracks = []
    Element.prototype.animate = function (frames, options) {
      const a = original.call(this,frames,options)
      if (this.classList.contains('fui-MenuPopover')) {
        a.pause()
        a.currentTime = 0
        window.tracks.push(a)
      }
      return a
    }
  })
  await page.keyboard.press(setup.open)
  await page.waitForFunction(()=>tracks.length===2 && document.activeElement.textContent==='Mail')
  const samples = []
  const states = []
  const timing = await page.evaluate(()=>tracks.map(a=>a.effect.getTiming()))
  for (const effect of timing) {
    assert.equal(effect.duration,400)
    assert.equal(effect.delay,0)
    assert.equal(effect.easing.replaceAll(' ',''),'cubic-bezier(0,0,0,1)')
  }
  for (const [i,ms] of [0,50,100,200,300,400].entries()) {
    await page.evaluate(t=>tracks.forEach(a=>a.currentTime=t),ms)
    const before = await measure(page,widths[Math.max(i-1,0)],setup.dir,ms)
    if (root && i) states.push(await record(page,root,key,before,'before',ms))
    if (i) await page.setViewportSize({...viewport,width:widths[i]})
    const after = await measure(page,widths[i],setup.dir,ms)
    if (root) states.push(await record(page,root,key,after,'after',ms))
    assert.equal(before.opacity,after.opacity)
    if (i) assert.notEqual(before.side,after.side)
    for (const [j,n] of after.labels.entries()) {
      const b = before.labels[j].box
      for (const k of [0,1]) near(n.box[k]-after.panel[k],b[k]-before.panel[k])
      for (const k of [2,3]) near(n.box[k],b[k])
    }
    samples.push({ms,before,after})
  }
  await page.evaluate(()=>tracks.forEach(a=>a.finish()))
  await page.keyboard.press(setup.close)
  await page.waitForFunction(()=>document.activeElement.textContent==='Share' &&
    document.querySelectorAll('.fui-MenuPopover').length===1)
  return root ? {...setup,timing,states} : {setup,samples}
}

async function main() {
  const root = process.argv.includes('--frames') && fs.mkdtempSync('../../target/rust/menu-child-transition-web-')
  if (root) console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  const cases = []
  try {
    for (const theme of root ? ['light','dark'] : ['light'])
    for (const scale of [1,2]) for (const mode of [0,1,2,3]) {
      for (const widths of [[900,720,590,720,900,590],[590,720,900,720,590,900]]) {
        const key = [theme,scale,mode,widths[0]].join('-')
        for (let attempt=1; attempt<=6; attempt++) {
          const page = await browser.newPage({offline:true,deviceScaleFactor:scale,
            viewport:{...viewport,width:widths[0]},reducedMotion:'no-preference'})
          try {
            page.setDefaultTimeout(6000)
            const data = {scale,mode,widths,...await observe(page,mode,widths,theme,root,key)}
            if (root) {
              fs.writeFileSync(root+'/'+key+'.json',
                JSON.stringify({version,chrome:browser.version(),theme,...data},null,2))
              console.log(key,attempt)
            } else cases.push(data)
            break
          } catch (err) {
            if (attempt===6 || !err.message.startsWith('Unstable Web capture:')) throw err
          } finally { await page.close() }
        }
      }
    }
    if (!root) console.log(JSON.stringify({version,chrome:browser.version(),cases}))
  } finally {
    await browser.close()
  }
}
main().catch(error=>{console.error(error);process.exitCode=1})
