// Seek the actual Fluent slide and fade, including unmount and re-entry.
const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture, settle} = require('./stable.cjs')
const {mount, viewport: wide, version} = require('./menu_popup_direction.cjs')
const narrow = process.argv.includes('--narrow')
const edges = process.argv.includes('--edges')
const above = process.argv.includes('--above')
assert([narrow, edges, above].filter(Boolean).length <= 1)
const viewport = edges ? {width:560, height:320} : above ? {...wide, width:590} : narrow ? {...wide, width:400} : wide
const edgeCode = edges && require('esbuild').buildSync({
  entryPoints:['menu_popup_edges.jsx'], bundle:true, write:false,
}).outputFiles[0].text

async function mountEdge(page, mode, dark) {
  await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
  await page.evaluate(dark=>{window.dark=dark},dark)
  await page.addScriptTag({content:edgeCode})
  await page.waitForSelector('.fui-MenuButton')
  const setup = Array(mode + 1).fill('Tab')
  for (const key of setup) await page.keyboard.press(key)
  const {dir,local} = await page.evaluate(mode=>{
    const button = document.querySelectorAll('.fui-MenuButton')[mode]
    if (document.activeElement !== button) throw Error('Unexpected trigger')
    return {dir:button.closest('.fui-FluentProvider').dir, local:getComputedStyle(button).direction}
  }, mode)
  assert.equal(dir, mode % 2 ? 'rtl' : 'ltr')
  assert.notEqual(dir, local)
  return {dir, local, setup, open:'Enter', close:'Escape'}
}

async function sample(page, root, key, mode, theme, motion) {
  const {dir, local, open, close, setup} = edges
    ? await mountEdge(page, mode, theme === 'dark')
    : await mount(page, mode, theme === 'dark', {longChild:above})
  const focus = edges ? 'مشاركة' : 'Mail'
  if (!edges) {
    await page.keyboard.press('Enter')
    await page.waitForFunction(() => document.activeElement.textContent === 'Share')
  }
  await settle(page)
  const anchor = await page.evaluate(() => {
    const {x,y,width,height} = document.activeElement.getBoundingClientRect()
    return [x,y,width,height]
  })
  await page.evaluate(() => {
    const animate = Element.prototype.animate
    window.slides = []
    Element.prototype.animate = function (frames, options) {
      const a = animate.call(this, frames, options)
      if (this.role === 'presentation') {
        a.pause()
        a.currentTime = 0
        window.slides.push(a)
      }
      return a
    }
  })
  const duration = motion === 'reduce' ? 1 : 400
  const states = []
  for (const stage of ['open', 'reopen']) {
    if (stage === 'reopen') {
      await page.keyboard.press(close)
      await page.waitForFunction(edges => document.activeElement.textContent === (edges ? 'Actions' : 'Share') &&
        document.querySelectorAll('.fui-MenuPopover').length === (edges ? 0 : 1), edges)
      await settle(page)
    }
    await page.evaluate(() => { window.slides.length = 0 })
    await page.keyboard.press(open)
    await page.waitForFunction(focus => slides.length === 2 && document.activeElement.textContent === focus,
      focus, {timeout: 4000})
    const timing = await page.evaluate(async () => {
      await Promise.allSettled(document.getAnimations().filter(a => !slides.includes(a)).map(a => a.finished))
      return slides.map(a => a.effect.getTiming())
    })
    for (const t of timing) {
      assert.equal(t.duration, duration)
      assert.equal(t.easing.replaceAll(' ', ''), 'cubic-bezier(0,0,0,1)')
    }
    for (const ms of duration === 1 ? [0,1] : [0,50,100,200,300,400]) {
      const data = await page.evaluate(async ({time,above}) => {
        for (const a of slides) a.currentTime = time
        await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))
        const panel = slides[0].effect.target
        const box = node => {
          const {x,y,width,height} = node.getBoundingClientRect()
          return [x,y,width,height]
        }
        const slots = '.fui-MenuItem__content,.fui-MenuItem__secondaryContent'
        const labels = Array.from(panel.querySelectorAll(above ? slots+',.fui-MenuItem__subText' : slots), node =>
          ({label: node.textContent, box: box(node)}))
        const extra = {}
        if (above) {
          extra.placement = panel.dataset.popperPlacement
          extra.runs = []
          const walker = document.createTreeWalker(panel, NodeFilter.SHOW_TEXT)
          for (let n = walker.nextNode(); n; n = walker.nextNode()) {
            const range = document.createRange()
            range.selectNodeContents(n)
            const rect = ({x,y,width,height}) => ({x,y,width,height})
            const fragments = Array.from(range.getClientRects(), rect)
            const s = getComputedStyle(n.parentElement)
            extra.runs.push({text:n.data, lines:fragments.length, fragments, box:rect(range.getBoundingClientRect()),
              font:[s.fontSize,s.fontWeight,s.lineHeight].map(parseFloat)})
          }
        }
        return {...extra, focus: document.activeElement.textContent, box: box(panel), labels,
          dir: getComputedStyle(panel).direction, opacity: Number(getComputedStyle(panel).opacity)}
      }, {time:ms, above})
      assert.equal(data.focus, focus)
      assert.equal(data.dir, dir)
      if (above) {
        const title = 'إرسال نسخة من ملف المشروع إلى فريق العمل المشترك (2026)'
        const subtitle = 'דוח שנתי (PDF 12)'
        assert.equal(data.placement, 'top')
        assert.deepEqual(data.runs.map(x => x.text), ['Mail', title, subtitle, 'F4'])
        assert.deepEqual(data.labels.map(x => x.label), ['Mail', title+subtitle, subtitle, 'F4'])
      } else {
        assert.deepEqual(data.labels.map(x => x.label),
          edges ? ['مشاركة', 'שינוי שם', 'F2', 'Delete'] : ['Mail', 'Link'])
      }
      const hashes = await capture(page, root+'/'+key+'-'+stage+'-'+ms+'.png',
        {frozen:true, store:root+'/frames'})
      states.push({stage, ms, timing, ...data, hashes})
    }
    await page.evaluate(() => { for (const a of slides) a.finish() })
    await settle(page)
  }
  const [x,y,w,h] = states.at(-1).box
  if (above) {
    assert.deepEqual([x,y,w,h], [dir === 'rtl' ? 124 : 166, -1, 300, 110])
    assert.equal(x + w/2, anchor[0] + anchor[2]/2)
    assert.equal(y + h, anchor[1])
    assert.deepEqual(states[0].box,[x,y+10,w,h])
  } else if (edges) {
    assert.equal(mode < 2 ? y : y+h, mode < 2 ? anchor[1]+anchor[3] : anchor[1])
    assert.equal(dir === 'ltr' ? x : x+w, dir === 'ltr' ? anchor[0] : anchor[0]+anchor[2])
  } else {
    const right = narrow ? dir === 'rtl' : dir === 'ltr'
    assert.equal(y, anchor[1])
    assert.equal(right ? x : x+w, right ? anchor[0]+anchor[2] : anchor[0])
  }
  return {dir, local, open, close, setup, anchor, states}
}

async function run() {
  const name = edges ? 'edges' : above ? 'above' : narrow ? 'flip' : 'motion'
  const root = fs.mkdtempSync('../../target/rust/menu-popup-'+name+'-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome', headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2])
      for (const motion of ['no-preference','reduce']) for (const mode of [1,0,2,3]) {
        const key = [theme,scale,motion,mode].join('-')
        for (let attempt=1; attempt<=6; attempt++) {
          const page = await browser.newPage({offline:true,viewport,deviceScaleFactor:scale,reducedMotion:motion})
          try {
            const data = await sample(page,root,key,mode,theme,motion)
            fs.writeFileSync(root+'/'+key+'.json',
              JSON.stringify({version,chrome:browser.version(),viewport,theme,scale,motion,...data},null,2))
            console.log(key, data.states.map(s => s.box[edges || above ? 1 : 0]).join(' '))
            break
          } catch (error) {
            if (attempt===6 || !error.message.includes('Unstable Web capture:')) throw error
          } finally { await page.close() }
        }
      }
  } finally { await browser.close() }
}
run().catch(e=>{console.error(e);process.exitCode=1})
