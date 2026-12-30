// Run from tools/reference with optional output parent inside target/rust.
const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const fromReference = require('node:module').createRequire(path.resolve('package.json'))
const version = fromReference('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version, '9.75.0')
const base = path.resolve('../../target/rust')
const parent = path.resolve(process.argv[2] || base)
assert(parent === base || parent.startsWith(base + path.sep))
const root = fs.mkdtempSync(path.join(parent, 'nav-split-life-web-'))
console.log(root)
const temp = path.join(root,'temp')
fs.mkdirSync(temp)
process.env.TEMP = process.env.TMP = process.env.TMPDIR = temp
const {chromium} = fromReference('playwright-core')
const {settle} = fromReference('./stable.cjs')
const code = fromReference('esbuild').buildSync({
  entryPoints:[path.join(__dirname,'nav-toggle-life.jsx')],nodePaths:[path.resolve('node_modules')],bundle:true,write:false
}).outputFiles[0].text

const slot='click Toggle slot', flip='click Flip default', after='click After'
const actions=[
  'start','Tab','Tab','Tab','Tab','Enter','Tab','Space','Tab','Shift+Tab','Shift+Tab','Enter',
  slot,after,'Shift+Tab','Shift+Tab','Tab','Tab',
  slot,flip,slot,slot,flip,slot,flip,flip,slot,
  after,'Shift+Tab','Space','Shift+Tab','Space','Shift+Tab','Enter','Tab','Enter','Tab','Enter','Tab',
  flip,flip,slot,flip,slot
]
function verify(states) {
  const focus=states.map(state=>state.focus)
  assert.deepEqual(focus.slice(1,12), ['Before','Home','Budget','Open budget','Open budget',
    'Pin budget','Pin budget','After','Pin budget','Open budget','Open budget'])
  assert.deepEqual(focus.slice(13,18),['After','Open budget','Budget','Open budget','After'])
  assert.deepEqual(focus.slice(27,39),['After','Pin budget','Pin budget','Open budget','Open budget',
    'Budget','Budget','Open budget','Open budget','Pin budget','Pin budget','After'])
  assert.deepEqual(states.flatMap(s=>s.callbacks.map(c=>[s.index,c.kind,c.name,c.pressed,c.prevented])),[
    [5,'actionClick','Open budget',null,false],[7,'toggleClick','Pin budget','false',false],
    [11,'actionClick','Open budget',null,false],[29,'toggleClick','Pin budget','false',false],
    [31,'actionClick','Open budget',null,false],[33,'select','Budget',null,false],
    [35,'actionClick','Open budget',null,false],[37,'toggleClick','Pin budget','true',false]
  ])
  assert.equal(states.at(-1).history,'Requests AT+AT+ABAT-.')
  let serial=3, previous=false, initial=false, shown=true, pressed=null
  for(const state of states) {
    if(state.action===flip) initial=!initial
    if(state.action===slot) shown=!shown
    if(!shown) pressed=null
    else if(!previous) {serial++;pressed=String(initial)}
    else if(state.callbacks[0]?.kind==='toggleClick') pressed=String(pressed!=='true')
    previous=shown
    assert.deepEqual([state.shown,state.defaultChecked,state.pressed],[shown,initial,pressed])
    const expected=['Home','Budget','Open budget']
    if(shown) expected.push('Pin budget')
    assert.deepEqual(state.buttons.map(b=>b.name),expected)
    assert.deepEqual(state.buttons.map(b=>b.id),shown?[1,2,3,serial]:[1,2,3])
    assert(state.buttons.every(b=>b.tabIndex===0))
    assert.deepEqual(state.buttons.filter(b=>b.current==='page').map(b=>b.name),[state.index<33?'Home':'Budget'])
    assert.deepEqual(state.ax,expected.map(name=>({name,pressed:name==='Pin budget'?pressed:null})))
    assert.deepEqual(state.buttons.map(({name,pressed})=>({name,pressed})),state.ax)
  }
}
async function run() {
  const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking']})
  try {
    const browserVersion=browser.version()
    let first
    for(const theme of ['light','dark']) for(const scale of [1,2]) {
      const key=theme+'-'+scale, states=[], blocked=[]
      const page=await browser.newPage({locale:'en-US',viewport:{width:640,height:420},
        deviceScaleFactor:scale,reducedMotion:'reduce',offline:true,serviceWorkers:'block'})
      await page.route('**/*',route=>{blocked.push(route.request().url());return route.abort()})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>{
        window.dark=dark
        window.callbacks=[]
        const ids=new WeakMap()
        let id=0
        window.identity=button=>{
          if(!ids.has(button)) ids.set(button,++id)
          return ids.get(button)
        }
      },theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Nav')
      const cdp=await page.context().newCDPSession(page)
      for(const [index,action] of actions.entries()) {
        if(action.startsWith('click ')) await page.getByRole('button',{name:action.slice(6),exact:true}).click()
        else if(index) await page.keyboard.press(action)
        await settle(page)
        const dom=await page.evaluate(()=>{
          const label=el=>el.getAttribute('aria-label')||el.textContent
          const history=document.querySelector('#history')
          const buttons=Array.from(document.querySelectorAll('nav button'),button=>({
            name:label(button),id:window.identity(button),tabIndex:button.tabIndex,
            pressed:button.getAttribute('aria-pressed'),current:button.getAttribute('aria-current')
          }))
          return {
            focus:document.activeElement===document.body?null:label(document.activeElement),
            shown:history.dataset.shown==='true',defaultChecked:history.dataset.default==='true',
            pressed:buttons.find(b=>b.name==='Pin budget')?.pressed??null,
            history:history.textContent,callbacks:window.callbacks.splice(0),buttons
          }
        })
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&n.role.value==='button'&&dom.buttons.some(b=>b.name===n.name?.value))
          .map(n=>({name:n.name.value,pressed:(n.properties||[]).find(p=>p.name==='pressed')?.value.value??null}))
        states.push({index,action,...dom,ax})
      }
      fs.writeFileSync(path.join(root,key+'.json'), JSON.stringify({version,browser:browserVersion,theme,scale,blocked,states},null,2)+'\n')
      await page.close()
      console.log(key,states.length,blocked)
      assert.deepEqual(blocked,[])
      verify(states)
      if(!first) {
        first=states
        const summary=states.map(({index,action,focus,shown,defaultChecked,pressed,history,buttons})=>({
          index,action,focus,shown,defaultChecked,pressed,history,
          current:buttons.find(b=>b.current==='page'||b.current==='true')?.name??null,
          order:buttons.map(b=>b.name+'#'+b.id).join(' > ')
        }))
        console.log('Final history',summary.at(-1).history)
        fs.writeFileSync(path.join(root,'summary.json'),JSON.stringify({version,browser:browserVersion,summary},null,2)+'\n')
      } else assert.deepEqual(states,first)
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
