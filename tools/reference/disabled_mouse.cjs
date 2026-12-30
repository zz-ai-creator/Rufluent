// Run from tools/reference. Check the disabled boundary separately from React.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const base = path.resolve('../../target/rust')
const output = path.resolve(process.argv[2] || base)
const rel = path.relative(base,output)
assert(!rel.startsWith('..') && !path.isAbsolute(rel))
const root = fs.mkdtempSync(path.join(output,'disabled-web-'))
process.env.TEMP = process.env.TMP = process.env.TMPDIR = root
console.log(root)
const {chromium} = require('playwright-core')
const html = `<!doctype html>
<style>
body {margin:0}
#wrap {position:absolute;left:20px;top:20px;width:200px;height:80px;background:#ddd}
#btn {position:absolute;left:20px;top:20px;width:120px;height:40px;border:0;padding:0;background:#acf}
#icon {position:absolute;left:36px;top:4px;background:#dde}
#out {position:absolute;left:240px;top:20px;width:80px;height:80px;background:#aea}
</style>
<div id="wrap"><button type="button" id="btn">
<svg id="icon" width="48" height="32" viewBox="0 0 48 32">
<path id="shape" fill="#223" d="M12 6h24v20H12z"/>
</svg></button></div><div id="out"></div>`
const points = {btn:[52,60],icon:[81,60],shape:[100,60],wrap:[192,60],out:[278,60]}
const specs = [
  {id:'normal'},
  {id:'disabled-start',start:true},
  {id:'disabled-after-down',disable:true},
  {id:'disabled-in-pointerdown',inline:true},
  {id:'restore-after-down',disable:true,restore:true},
  {id:'enable-before-up',start:true,restore:true},
  {id:'leave-normal',end:'out'},
  {id:'leave-disabled',disable:true,end:'out'},
  {id:'leave-wrap',disable:true,end:'wrap'},
  {id:'leave-restore',disable:true,restore:true,end:'out'},
  {id:'capture-wrap',capture:'wrap'},
  {id:'capture-wrap-disabled',disable:true,capture:'wrap'},
  {id:'capture-wrap-then-disable',capture:'wrap',late:true},
  {id:'capture-out-disabled',disable:true,capture:'out'},
  {id:'capture-btn-disabled',disable:true,capture:'btn',end:'out'},
  {id:'capture-btn-then-disable',capture:'btn',late:true,end:'out'},
  {id:'capture-icon-disabled',disable:true,capture:'icon',end:'out'},
  {id:'capture-btn-normal',capture:'btn',end:'out'},
  {id:'capture-release',disable:true,capture:'wrap',release:true},
  {id:'capture-from-disabled-start',start:true,capture:'wrap'},
]
async function sample(page, hit, spec) {
  await page.mouse.move(...points.out)
  await page.setContent(html)
  await page.evaluate(spec=>{
    const ids = ['wrap','btn','icon','shape','out']
    const nodes = ids.map(id=>document.getElementById(id))
    const button = document.getElementById('btn')
    const name = node=>node===document?'document':node===window?'window':node?.id||node?.nodeName||null
    window.ev = []
    const seen = new WeakMap()
    const owner = id=>nodes.filter(n=>n.hasPointerCapture(id)).map(name)
    button.disabled = !!spec.start
    window.stage = 'approach'
    window.captureState = ()=>({disabled:button.disabled,owners:owner(window.ptr),active:name(document.activeElement)})
    for (const target of [document,...nodes]) for (const capture of [true,false]) {
      for (const type of ['pointerdown','mousedown','pointerup','mouseup','click','pointercancel',
        'pointerout','pointerleave','mouseout','mouseleave','gotpointercapture','lostpointercapture']) {
        target.addEventListener(type,e=>{
          if (window.stage==='approach') return
          if (type==='pointerdown') window.ptr=e.pointerId
          let entry=seen.get(e)
          if (!entry) {
            entry={stage:window.stage,type,target:name(e.target),related:name(e.relatedTarget),
              physical:name(document.elementFromPoint(e.clientX,e.clientY)),xy:[e.clientX,e.clientY],
              path:e.composedPath().map(name),trusted:e.isTrusted,bubbles:e.bubbles,
              cancelable:e.cancelable,button:e.button,buttons:e.buttons,owners:owner(window.ptr),listeners:[]}
            seen.set(e,entry)
            window.ev.push(entry)
          }
          entry.listeners.push([name(target),capture?'capture':'bubble',e.eventPhase,button.disabled,e.defaultPrevented])
          if (spec.inline && target===document && capture && type==='pointerdown') button.disabled=true
        },capture)
      }
    }
  },spec)
  const origin=points[hit]
  await page.mouse.move(...origin)
  assert.equal(await page.evaluate(([x,y])=>document.elementFromPoint(x,y).id,origin),hit)
  const stage = name=>page.evaluate(name=>{window.stage=name},name)
  await stage('down')
  await page.mouse.down()
  const states = {}
  states.down = await page.evaluate(()=>window.captureState())
  await stage('held')
  if (spec.disable) await page.evaluate(()=>{document.getElementById('btn').disabled=true})
  if (spec.capture) {
    await page.evaluate(name=>document.getElementById(name).setPointerCapture(window.ptr),spec.capture)
    await page.mouse.move(origin[0]+1,origin[1])
    await page.mouse.move(...origin)
    if (spec.late) await page.evaluate(()=>{document.getElementById('btn').disabled=true})
    if (spec.release) await page.evaluate(name=>document.getElementById(name).releasePointerCapture(window.ptr),spec.capture)
  }
  states.held = await page.evaluate(()=>window.captureState())
  if (spec.end) {
    await stage('leave')
    await page.mouse.move(...points[spec.end])
  }
  if (spec.restore) await page.evaluate(()=>{document.getElementById('btn').disabled=false})
  states.before = await page.evaluate(()=>window.captureState())
  await stage('release')
  await page.mouse.up()
  states.after = await page.evaluate(()=>window.captureState())
  await stage('exit')
  await page.mouse.move(...points.out)
  const events=await page.evaluate(()=>window.ev)
  assert(events.every(e=>e.trusted && e.listeners.length>0))
  assert.equal(events.filter(e=>e.type==='pointerdown').length,1)
  assert.equal(events.filter(e=>e.type==='pointerup').length,1)
  // Pointer events reach the document, while compatibility events on descendants
  // stop immediately before an effective disabled button in the event path.
  const edge = kind=>events.filter(e=>e.type===kind)
  for (const kind of ['pointerdown','pointerup']) {
    const [event] = edge(kind)
    assert.equal(event.listeners[0][0],'document')
    assert.equal(event.listeners.at(-1)[0],'document')
    const mouse = edge(kind==='pointerdown'?'mousedown':'mouseup')
    const disabled = kind==='pointerdown' ? states.down.disabled : states.before.disabled
    const cut = disabled ? event.path.indexOf('btn') : -1
    const path = cut < 0 ? event.path : event.path.slice(0,cut)
    assert.deepEqual(mouse.map(e=>e.path),path.length ? [path] : [])
    if (kind==='pointerup' && cut >= 0) assert.deepEqual(edge('click').map(e=>e.path),mouse.map(e=>e.path))
  }
  assert.deepEqual(states.after.owners,[])
  return {hit,spec,states,events}
}
async function run() {
  const browser = await chromium.launch({channel:'chrome',headless:true})
  try {
    let first
    for (const scale of [1,2]) {
      const page = await browser.newPage({offline:true,viewport:{width:340,height:120},deviceScaleFactor:scale})
      const cases=[]
      for (const hit of ['btn','icon','shape']) for (const spec of specs) {
        cases.push(await sample(page,hit,spec))
      }
      const data = {browser:browser.version(),scale,points,cases}
      fs.writeFileSync(path.join(root,scale+'.json'),JSON.stringify(data,null,2))
      const summary = cases.map(({hit,spec,events})=>{
        const types = ['pointerdown','mousedown','pointerup','mouseup','click','gotpointercapture','lostpointercapture']
        const event = t=>events.filter(e=>e.type===t).map(e=>e.target+'('+e.listeners.length+')').join(',')||'-'
        return [hit,spec.id,...types.map(event)].join('\t')
      })
      fs.writeFileSync(path.join(root,scale+'.tsv'),['hit\tcase\tpointerdown\tmousedown\tpointerup\tmouseup\tclick\tgot\tlost',...summary].join('\n')+'\n')
      if (first) assert.deepEqual(cases.map(c=>c.events),first.map(c=>c.events))
      console.log(browser.version(),scale,cases.length)
      first??=cases
      await page.close()
    }
  } finally {
    await browser.close()
  }
}
run().catch(e=>{console.error(e);process.exitCode=1})
