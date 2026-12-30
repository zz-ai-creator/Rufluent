const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
const resizeMotion=process.argv.includes('--resize-motion')
const resize=resizeMotion||process.argv.includes('--resize')
const scroll=process.argv.includes('--scroll')
const edges=resize||scroll||process.argv.includes('--edges')
const entry=scroll?'popover-scroll.jsx':edges?'popover-edges.jsx':'popovers.jsx'
const code=require('esbuild').buildSync({entryPoints:[entry],bundle:true,write:false}).outputFiles[0].text
async function run(){
  const arrows=edges||process.argv.includes('--arrows')
  const suite=scroll?'popover-scroll':resizeMotion?'popover-resize-motion':resize?'popover-resize':edges?'popover-edges':arrows?'popover-arrows':'popovers'
  const root=fs.mkdtempSync('../../target/rust/'+suite+'-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({viewport:{width:600,height:400},deviceScaleFactor:scale,reducedMotion:resizeMotion?'no-preference':'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.evaluate(flag=>window.withArrow=flag,arrows)
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      if(resizeMotion)await page.evaluate(()=>{
        const animate=Element.prototype.animate
        window.entrances=[]
        Element.prototype.animate=function(frames,options){
          const animation=animate.call(this,frames,options)
          if(this.classList.contains('fui-PopoverSurface'))window.entrances.push(animation.effect.getTiming().duration)
          return animation
        }
      })
      const sequence=scroll?['rest','Tab','Enter',[0,80],[0,96],[1,120],[1,-120],[0,-96],[0,-80],'Escape',
        'Tab','Enter',[1,120],[1,144],[0,80],[0,-80],[1,-144],[1,-120],'Escape']:
        resize?['rest','Tab','Tab','Tab','Tab','Enter',800,760,600,800,600,'Escape',800,'Enter','Escape']:
        edges?['rest',...Array(4).fill(['Tab','Enter','Escape']).flat()]:
        ['rest','Tab','Enter','Enter','Tab','Space','Escape','Status','After','Options','Escape','Details','After']
      for(const action of sequence){
        let point
        if(Array.isArray(action)){
          const [index,dy]=action
          const pane=page.locator('[data-pane]').nth(index)
          const y=await pane.evaluate(e=>e.scrollTop)
          await page.mouse.move(24+300*index,160)
          await page.mouse.wheel(0,dy)
          await page.waitForFunction(([index,y])=>document.querySelectorAll('[data-pane]')[index].scrollTop===y,[index,y+dy])
        }else if(typeof action==='number'){
          await page.setViewportSize({width:action,height:400})
          await page.waitForFunction(width=>window.innerWidth===width,action)
        }else if(['Details','Status','Options','After'].includes(action)){
          const b=await page.getByRole('button',{name:action,exact:true}).boundingBox()
          point=[b.x+b.width/2,b.y+b.height/2]
          await page.mouse.click(...point)
        }else if(action!=='rest') await page.keyboard.press(action)
        await settle(page)
        const state=await page.evaluate(()=>({
          history:document.querySelector('#history')?.textContent,
          items:[...document.querySelectorAll('button,.fui-PopoverSurface')].filter(e=>e.offsetWidth).map(e=>{
            const b=e.getBoundingClientRect(),css=getComputedStyle(e)
            return {name:e.getAttribute('aria-label')||e.textContent,role:e.getAttribute('role')||e.localName,
              bounds:[b.x,b.y,b.width,b.height],focused:e===document.activeElement,disabled:!!e.disabled,
              popup:e.getAttribute('aria-haspopup'),expanded:e.getAttribute('aria-expanded'),
              style:[css.backgroundColor,css.color,css.filter,css.padding]}
          })
        }))
        if(key==='light-1')console.log(action,state.history,state.items.filter(x=>x.focused||x.role!=='button').map(x=>[x.name,x.bounds]))
        if(scroll)state.scrollTop=await page.locator('[data-pane]').evaluateAll(nodes=>nodes.map(e=>e.scrollTop))
        if(arrows&&state.items.length>(scroll?2:4)){
          if(edges)state.placement=await page.locator('.fui-PopoverSurface').evaluate(e=>e.dataset.popperPlacement)
          state.arrow=await page.locator('.fui-PopoverSurface > div:first-child').evaluate(e=>{
            const b=e.getBoundingClientRect(),style=getComputedStyle(e)
            return {bounds:[b.x,b.y,b.width,b.height],width:style.width,transform:style.transform}
          })
          assert.ok(state.arrow.bounds[2]>0)
        }
        if(resize){
          state.width=page.viewportSize().width
          if(state.arrow)assert.equal(state.placement,state.width===600?'left-start':'right-start')
          if(resizeMotion){
            state.entrances=await page.evaluate(()=>window.entrances.slice())
            assert.deepEqual(state.entrances,Array(sequence.slice(0,states.length+1).filter(k=>k==='Enter').length*2).fill(400))
          }
        }
        const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png',edges?{store:root+'/frames'}:{})
        states.push({action,point,...state,hashes})
      }
      assert.equal(states.length,scroll?19:resize?15:13)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),states},null,2))
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
