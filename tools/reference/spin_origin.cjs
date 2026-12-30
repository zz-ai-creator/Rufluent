// Trace the native press that Fluent passes back to onChange. Use the original
// JSX and recorded gestures, with an observation beside the existing log.
const fs = require('node:fs')
const path = require('node:path')
const {createHash} = require('node:crypto')
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const esbuild = require('esbuild')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const hash = body => createHash('sha256').update(body).digest('hex')
const jsx = fs.readFileSync('spins.jsx','utf8')
const log = 'window.requests.push([name,e.type,data.value,data.displayValue])'
assert.equal(jsx.split(log).length, 2)
const source = jsx.replace(log, '(window.observeSpin(name,e,data),'+log+')')
const code = esbuild.buildSync({
  stdin:{contents:source, loader:'jsx', resolveDir:process.cwd()},
  bundle:true, write:false
}).outputFiles[0].text

function observe(dark) {
  window.dark = dark
  const origins = new WeakMap()
  const events = window.spinEvents = []
  for (const type of ['pointerdown','mousedown','pointerup','mouseup','mouseleave','pointercancel']) {
    document.addEventListener(type, e => {
      const b = e.target.closest?.('button')
      if (type==='mouseleave' && (!b || b!==e.target)) return
      if (type==='mousedown') origins.set(e,events.length)
      events.push({type, button:b?.getAttribute('aria-label') ?? null, tag:e.target.tagName,
                   trusted:e.isTrusted, disabled:b?.disabled ?? null, ms:Date.now(),
                   pointerId:e.pointerId ?? null, x:e.clientX, y:e.clientY})
    }, {capture:true,passive:true})
  }
  window.observeSpin = (name,e,data) => {
    events.push({type:'request',name,value:data.value,origin:origins.get(e.nativeEvent) ?? null,
                 ms:Date.now(), trusted:e.nativeEvent.isTrusted})
  }
}

async function record(browser, ref, profile, boundary) {
  assert.equal(ref.browser,browser.version())
  assert.equal(ref.version,version)
  const [theme,scale] = profile.split('-')
  const page = await browser.newPage({viewport:{width:272,height:512},deviceScaleFactor:+scale,offline:true})
  const errors=[]
  page.on('pageerror',e=>errors.push(e.message))
  try {
    const manual = boundary || ref.pointerClock
    if (manual) {
      await page.clock.install({time:new Date('2026-01-01T00:00:00Z')})
      await page.clock.pauseAt(new Date('2026-01-01T00:00:10Z'))
    }
    await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
    await page.evaluate(observe,theme==='dark')
    await page.addScriptTag({content:code})
    await page.waitForSelector('input',{state:'attached'})
    await page.evaluate(()=>document.fonts.ready)
    const cdp=await page.context().newCDPSession(page)
    if(!manual)await cdp.send('Emulation.setVirtualTimePolicy',{policy:'pause'})
    async function advance(budget){
      if(manual)return page.clock.runFor(budget)
      const done = new Promise(resolve=>cdp.once('Emulation.virtualTimeBudgetExpired',resolve))
      await cdp.send('Emulation.setVirtualTimePolicy',{policy:'advance',budget})
      await done
    }
    const rows=[]
    if (boundary) {
      assert(!ref.realtime)
      const pos = async dir => {
        const box=await page.locator('button[aria-label="Limit '+dir+'"]').boundingBox()
        return [box.x+box.width/2,box.y+box.height/2]
      }
      const up=await pos('up'), down=await pos('down')
      const actions=[{pointerDown:down},{advanceMs:301},{pointerUp:down},{advanceMs:500},
                     {pointerDown:up},{advanceMs:ref.release}]
      if (ref.leaveFirst) actions.push({pointerMove:[6,6]},{advanceMs:500},{pointerUp:[6,6]},{advanceMs:500})
      else actions.push({pointerUp:up},{advanceMs:1200-ref.release},{pointerMove:[6,6]},{advanceMs:500})
      for(const action of actions) rows.push({label:'Limit',action})
    } else rows.push(...ref.rows)
    const checkpoints=[]
    let point
    for(const row of rows){
      const {action,label}=row
      if (action.pointerDown) {
        point=action.pointerDown
        await page.mouse.move(...point)
        await page.mouse.down()
      } else if(action.pointerMove){
        point=action.pointerMove
        await page.mouse.move(...point)
      } else if(action.pointerUp){
        assert.deepEqual(action.pointerUp,point)
        await page.mouse.up()
      } else await advance(action.advanceMs)
      const state=await page.evaluate(label=>{
        const input=document.querySelector('input[aria-label="'+label+'"]')
        return {offset:window.spinEvents.length,requests:window.requests.map(([name,type,value,display])=>[name,type,value,display ?? null]),value:input.value,now:input.ariaValueNow}
      },label)
      if(!boundary)assert.deepEqual({action,label,value:state.value,now:state.now,requests:state.requests},row)
      checkpoints.push({action,label,...state})
    }
    if(boundary)assert.deepEqual(checkpoints.at(-1).requests,ref.requests)
    const events=await page.evaluate(()=>window.spinEvents)
    assert.deepEqual(errors,[])
    return {checkpoints,events}
  }finally{await page.close()}
}

async function run(){
  const [timers,pointer,limit,leave]=process.argv.slice(2)
  assert.equal(process.argv.length,6)
  const root=fs.mkdtempSync('../../target/rust/spin-origin-web-')
  console.log(path.resolve(root))
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const manifest={version,browser:browser.version(),jsx:hash(jsx),observed:hash(source),cases:{}}
  async function sample(id,folder,file,profile,boundary){
    const raw=fs.readFileSync(path.join(folder,file))
    const data=await record(browser,JSON.parse(raw),profile,boundary)
    const body=JSON.stringify(data)
    fs.writeFileSync(path.join(root,id+'.json'),body)
    manifest.cases[id]={reference:hash(raw),record:hash(body)}
    console.log(id,data.checkpoints.length,data.events.length)
  }
  try{
    for(const profile of ['light-1','light-2','dark-1','dark-2']){
      await sample('timers-'+profile,timers,profile+'.json',profile,false)
      await sample('pointer-'+profile,pointer,profile+'.json',profile,false)
    }
    for(const ms of [150,600,1200]){
      if(ms!==1200)await sample('release-'+ms,limit,ms+'.json','light-1',true)
      await sample('leave-'+ms,leave,ms+'.json','light-1',true)
    }
    fs.writeFileSync(path.join(root,'manifest.json'),JSON.stringify(manifest,null,2))
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
