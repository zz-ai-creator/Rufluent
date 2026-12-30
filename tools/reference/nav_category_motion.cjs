// Scrub the animations created by Fluent, including the exit before unmount.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const {chromium} = require('playwright-core')
const {capture,settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
const code = require('esbuild').buildSync({
  entryPoints:['nav_category_motion.jsx'], bundle:true, write:false
}).outputFiles[0].text

async function observe(page, root, key, dark, reduced) {
  await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
  await page.evaluate(value=>{window.dark=value}, dark)
  await page.addScriptTag({content:code})
  await page.waitForSelector('.fui-NavCategoryItem')
  await settle(page)
  await page.evaluate(()=>{
    const animate = Element.prototype.animate
    window.tracks = []
    Element.prototype.animate = function(...args) {
      const track = animate.apply(this,args)
      if (this.closest('[data-section]')) {
        track.pause()
        track.currentTime = 0
        tracks.push(track)
      }
      return track
    }
  })
  const states = []
  async function record(section, open, ms, timing) {
    const rows = await page.evaluate(()=>{
      const box = node=>{
        const {x,y,width,height} = node.getBoundingClientRect()
        return [x,y,width,height]
      }
      return Array.from(document.querySelectorAll('[data-section]'),node=>{
        const header = node.querySelector('.fui-NavCategoryItem')
        const icon = header.querySelector('.fui-NavCategoryItem__expandIcon')
        const group = node.querySelector('.fui-NavSubItemGroup')
        const tail = node.querySelector('[data-tail]')
        const css = getComputedStyle(header)
        return {name:node.dataset.section,dir:css.direction,header:box(header),
          slot:[box(header)[0]+icon.offsetLeft,box(header)[1]+icon.offsetTop,icon.offsetWidth,icon.offsetHeight],
          rotate:getComputedStyle(icon).rotate,focused:document.activeElement===header,
          expanded:header.getAttribute('aria-expanded'),tail:box(tail),
          group:group && box(group), opacity:group && Number(getComputedStyle(group).opacity),
          items:Array.from(node.querySelectorAll('.fui-NavSubItem'),el=>({name:el.textContent,box:box(el)}))}
      })
    })
    assert.equal(rows.length,2)
    assert.equal(rows[section].expanded,String(open))
    assert.equal(rows[section].focused,true)
    const hashes = await capture(page,root+'/'+key+'-'+states.length+'.png',{frozen:true,store:root+'/frames'})
    states.push({section,open,ms,rows,hashes,timing})
  }
  const times = reduced ? [0,1] : [0,50,75,100,125,150,200]
  for (const section of [0,1]) {
    await page.keyboard.press('Tab')
    await settle(page)
    await record(section,false,null,[])
    for (const open of [true,false]) {
      await page.evaluate(()=>{window.tracks=[]})
      await page.keyboard.press('Enter')
      await page.waitForFunction(()=>tracks.length>=4)
      const timing = await page.evaluate(()=>tracks.map(a=>{
        const {duration,easing} = a.effect.getTiming()
        const first = a.effect.getKeyframes()[0]
        return {duration,easing,property:['rotate','maxHeight','opacity'].find(k=>k in first) || 'spacing'}
      }))
      assert.equal(timing.length,4)
      for (const ms of times) {
        if (ms===times.at(-1)) {
          await page.evaluate(()=>tracks.forEach(a=>a.finish()))
          await page.waitForFunction(([n,mounted])=>
            !!document.querySelectorAll('[data-section]')[n].querySelector('.fui-NavSubItemGroup')===mounted,
            [section,open])
          await settle(page)
        } else {
          await page.evaluate(ms=>tracks.forEach(a=>{a.currentTime=Math.min(ms,a.effect.getTiming().duration)}),ms)
        }
        await record(section,open,ms,timing)
      }
    }
  }
  return states
}

async function main() {
  assert.equal(version,'9.75.0')
  const root = fs.mkdtempSync('../../target/rust/nav-category-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2])
    for (const motion of ['no-preference','reduce']) {
      const key = [theme,scale,motion].join('-')
      const page = await browser.newPage({offline:true,deviceScaleFactor:scale,reducedMotion:motion,
        viewport:{width:540,height:212}})
      page.setDefaultTimeout(5000)
      const states = await observe(page,root,key,theme==='dark',motion==='reduce')
      fs.writeFileSync(root+'/'+key+'.json',
        JSON.stringify({version,browser:browser.version(),theme,scale,motion,states},null,2))
      console.log(key,states.length)
      await page.close()
    }
  } finally {await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
