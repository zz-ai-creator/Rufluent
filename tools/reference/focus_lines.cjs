const fs = require('node:fs')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const {capture, settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const code = require('esbuild').buildSync({entryPoints:['focus_lines.jsx'],bundle:true,write:false}).outputFiles[0].text
const viewport = {width:368, height:408}
const names = ['Name','Files','Count','Format','Color','Notes']
const motion = process.argv.includes('--motion')
const pointer = process.argv.includes('--pointer')
const hover = process.argv.includes('--hover')
assert([motion,pointer,hover].filter(Boolean).length <= 1)

async function sample(page, root, key, name, time, phase) {
  const data = await page.evaluate(({names, time}) => {
    if (time !== null) {
      for (const animation of window.indicators) animation.currentTime = time
    }
    const fields = names.map(label => {
      const element = document.querySelector('[aria-label="'+label+'"]')
      let outer = element
      while (!outer.parentElement.classList.contains('fui-FluentProvider')) outer=outer.parentElement
      const {x,y,width,height} = outer.getBoundingClientRect()
      const field = {label,box:[x,y,width,height],focused:outer.contains(document.activeElement)}
      if (time !== null) {
        const style = getComputedStyle(outer,'::after')
        field.scaleX = new DOMMatrix(style.transform).a
        field.timing = [style.transitionDuration,style.transitionDelay,style.transitionTimingFunction]
      }
      return field
    })
    return {fields,active:document.activeElement.getAttribute('aria-label')}
  }, {names, time})
  assert.equal(data.active,hover ? null : name)
  assert.deepEqual(data.fields.filter(f=>f.focused).map(f=>f.label),hover ? [] : [name === 'Open Color' ? 'Color' : name])
  if (hover) {
    assert.equal(await page.evaluate(label => document.querySelector('[aria-label="'+label+'"]').matches(':hover'),name),phase === 'hover')
    data.target = name
  }
  const suffix = phase ? name+'-'+phase : time === null ? name : name+'-'+time
  const hashes = await capture(page,root+'/'+key+'-'+suffix+'.png',{store:root+'/frames',frozen:time !== null})
  return time === null ? {...data,hashes,phase} : {...data,hashes,time}
}

async function pointerStates(page, root, key, name, states) {
  await settle(page)
  const point = await page.evaluate(label => {
    let el = document.querySelector('[aria-label="'+label+'"]')
    while (!el.parentElement.classList.contains('fui-FluentProvider')) el=el.parentElement
    const {x,y} = el.getBoundingClientRect()
    return [x+100,y+16]
  }, name)
  await page.mouse.move(...point)
  await settle(page)
  states.push(await sample(page,root,key,name,null,'hover'))
  // Skip the OS picker and avoid pressing the same combobox twice.
  if (!hover && name !== 'Format' && name !== 'Open Color') {
    await page.mouse.down()
    await settle(page)
    states.push(await sample(page,root,key,name,null,'down'))
    await page.mouse.up()
    if (name === 'Color') await page.keyboard.press('Escape')
  }
  await page.mouse.move(4,4)
  await settle(page)
  states.push(await sample(page,root,key,name,null,'out'))
}

async function run() {
  const prefix = motion ? 'focus-motion' : pointer ? 'focus-pointer' : hover ? 'field-hover' : 'focus-lines'
  const root = fs.mkdtempSync('../../target/rust/'+prefix+'-web-')
  console.log(root)
  const browser = await chromium.launch({channel:'chrome'})
  try {
    for (const theme of ['light','dark']) for (const scale of [1,2]) {
      const key = theme+'-'+scale, states = []
      const page = await browser.newPage({offline:true,locale:'en-US',viewport,
        deviceScaleFactor:scale,reducedMotion:motion?'no-preference':'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark => window.dark = dark, theme === 'dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('textarea')
      if (motion) {
        await settle(page)
        await page.evaluate(() => {
          document.addEventListener('focusin', () => {
            window.indicators = document.getAnimations()
            for (const animation of window.indicators) animation.pause()
          })
        })
      }
      for (const name of hover ? names : [...names.slice(0,5),'Open Color','Notes']) {
        if (!hover) await page.keyboard.press('Tab')
        if (pointer || hover) {
          await pointerStates(page,root,key,name,states)
          continue
        }
        if (!motion) {
          await settle(page)
          states.push(await sample(page,root,key,name,null))
          continue
        }
        const durations = await page.evaluate(async () => {
          await Promise.all(window.indicators.map(a=>a.ready))
          return window.indicators.map(a => {
            if (a.transitionProperty !== 'transform' || a.effect.pseudoElement !== '::after')
              throw Error('Unexpected editor transition')
            return a.effect.getTiming().duration
          }).sort((a,b)=>a-b)
        })
        assert.deepEqual(durations, name === 'Name' ? [200] : name === 'Open Color' ? [] : [50,200])
        for (const time of durations.length ? [0,25,50,100,150,200] : [200])
          states.push(await sample(page,root,key,name,time))
        await page.evaluate(() => { for (const a of window.indicators) a.finish() })
        await settle(page)
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,theme,scale,viewport,chrome:browser.version(),states},null,2))
      await page.close()
    }
  } finally { await browser.close() }
}
run().catch(e=>{console.error(e);process.exitCode=1})
