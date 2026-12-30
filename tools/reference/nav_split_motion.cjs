// Freeze linked transitions before comparing an outgoing and an incoming split row.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const {chromium} = require('playwright-core')
const {capture,settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
const code = require('esbuild').buildSync({
  entryPoints:['nav_split_motion.jsx'], bundle:true, write:false
}).outputFiles[0].text

async function observe(page,root,key,dark) {
  await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
  await page.evaluate(value=>{window.dark=value},dark)
  await page.addScriptTag({content:code})
  await page.waitForSelector('.fui-SplitNavItem')
  await settle(page)
  const points = await page.evaluate(()=>{
    window.rows = Array.from(document.querySelectorAll('.fui-SplitNavItem'))
    window.tracks = []
    // Reduced-motion opacity lasts 0.01 ms. Pause before the next frame.
    function freeze() {
      if (!window.armed) return
      window.tracks=document.getAnimations().filter(a=>a instanceof CSSTransition)
      for (const a of tracks) {
        a.pause()
        a.currentTime=0
      }
    }
    document.addEventListener('mousemove',freeze,true)
    document.addEventListener('focusin',freeze,true)
    window.armed=true
    return rows.map(row=>{
      const {x,y,width,height} = row.firstElementChild.getBoundingClientRect()
      return [x+width/2,y+height/2]
    })
  })
  assert.equal(points.length,4)
  const states = []
  async function record(action,ms) {
    const data = await page.evaluate(ms=>{
      for (const a of tracks) a.currentTime = Math.min(ms,a.effect.getTiming().duration)
      function box(node) {
        const {x,y,width,height} = node.getBoundingClientRect()
        return [x,y,width,height]
      }
      return rows.map(row=>({
        dir:getComputedStyle(row).direction, box:box(row), color:getComputedStyle(row).backgroundColor,
        buttons:Array.from(row.querySelectorAll('button,a'),el=>{
          const range = document.createRange()
          range.selectNodeContents(el)
          const svg = el.querySelector('svg')
          const css = getComputedStyle(el)
          return {name:el.getAttribute('aria-label')||el.textContent, tag:el.localName,
            pressed:el.getAttribute('aria-pressed'),current:el.getAttribute('aria-current'),
            href:el.getAttribute('href'),focused:el===document.activeElement,
            opacity:Number(css.opacity), background:css.backgroundColor,
            padding:[css.paddingTop,css.paddingRight,css.paddingBottom,css.paddingLeft],
            box:box(el), icon:svg && box(svg), text:svg ? null : box(range)}
        })
      }))
    },ms)
    const hashes = await capture(page,root+'/'+key+'-'+states.length+'.png',{frozen:true,store:root+'/frames'})
    states.push({action,ms,rows:data,hashes})
  }
  async function sample(action) {
    const timing = await page.evaluate(()=>{
      return tracks.map(a=>{
        a.pause()
        a.currentTime=0
        const {duration,easing}=a.effect.getTiming()
        return {property:a.transitionProperty,duration,easing}
      })
    })
    assert.equal(timing.filter(t=>t.property==='opacity').length,[1,2,3,4,2,1][(states.length-1)/4])
    for (const ms of [0,50,100,150]) {
      await record(action,ms)
      states.at(-1).timing=timing
    }
    await page.evaluate(()=>tracks.forEach(a=>a.finish()))
    await settle(page)
    await page.evaluate(()=>{window.tracks=[]})
  }
  await record(null,0)
  for (const point of [...points,[4,4]]) {
    await page.mouse.move(...point)
    await sample(point)
  }
  for (let i=0;i<10;i++) {
    await page.keyboard.press('Tab')
    if (i===0) {
      await sample('Tab')
      await page.evaluate(()=>{window.armed=false})
    }
    else {
      await settle(page)
      await record('Tab',150)
    }
    if (i===3) {
      await page.keyboard.press('Space')
      await settle(page)
      await record('Space',150)
    }
  }
  return states
}

async function main() {
  assert.equal(version,'9.75.0')
  const root = fs.mkdtempSync('../../target/rust/nav-split-motion-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2])
    for (const motion of ['no-preference','reduce']) {
      const key = [theme,scale,motion].join('-')
      const page = await browser.newPage({offline:true,deviceScaleFactor:scale,reducedMotion:motion,
        viewport:{width:320,height:224}})
      const states = await observe(page,root,key,theme==='dark')
      fs.writeFileSync(root+'/'+key+'.json',
        JSON.stringify({version,browser:browser.version(),theme,scale,motion,states},null,2))
      console.log(key,states.length)
      await page.close()
    }
  } finally {await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
