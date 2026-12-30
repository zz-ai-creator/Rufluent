const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['spin_empty.jsx'],bundle:true,write:false}).outputFiles[0].text
const pointer=process.argv[2]==='--pointer'
const editing=process.argv[2]==='--editing'
assert.equal(process.argv.length,pointer||editing?3:2)
const actions=editing?["start","Tab","6","Enter","5","Escape","4","Tab","7","Tab","ArrowUp","Tab","ArrowDown","Tab","Enter","Shift+Tab","Shift+Tab","Shift+Tab","Shift+Tab","ArrowDown"]:pointer?['start',...['Amount:up','Pending:down','Pending:up','Local:down','Free:up'].flatMap(
  id=>[id,'hold','release'])]:['start','Tab','ArrowUp','Home','End','Tab','ArrowDown','ArrowUp','PageUp','6','Escape','5','Enter','Tab','ArrowDown','ArrowUp','Tab','ArrowDown','Tab','Enter','Shift+Tab','Shift+Tab','Shift+Tab','Shift+Tab','PageDown']
async function run(){
  const root=fs.mkdtempSync(editing?'../../target/rust/spin-empty-edit-':pointer?'../../target/rust/spin-empty-pointer-':'../../target/rust/spin-empty-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:272,height:280},deviceScaleFactor:scale,offline:true,reducedMotion:'reduce'})
      if(pointer){
        await page.clock.install({time:new Date('2026-01-01T00:00:00Z')})
        await page.clock.pauseAt(new Date('2026-01-01T00:00:10Z'))
      }
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('input')
      const cdp=await page.context().newCDPSession(page)
      await cdp.send('Accessibility.enable')
      await page.evaluate(()=>{
        window.focusEvents=[]
        for(const type of ['focusin','focusout'])document.addEventListener(type,e=>{
          const node=e.target
          const name=node.closest('.fui-SpinButton')?.querySelector('input')?.getAttribute('aria-label')
          window.focusEvents.push([type,node.tagName,name??null,node.disabled])
        },true)
      })
      const states=[],points={}
      for(const action of actions){
        if(pointer){
          if(action.includes(':')){
            const [name,direction]=action.split(':')
            const box=await page.locator('input[aria-label="'+name+'"]').locator('..').locator('button').nth(direction==='up'?0:1).boundingBox()
            points[action]=[Math.floor(box.x+box.width/2),Math.floor(box.y+box.height/2)]
            await page.mouse.move(...points[action])
            await page.mouse.down()
          }else if(action==='hold')await page.clock.runFor(700)
          else if(action==='release')await page.mouse.up()
        }else if(/^\d$/.test(action)){
          await page.keyboard.press('Control+a')
          await page.keyboard.type(action)
        }else if(action!=='start')await page.keyboard.press(action)
        if(pointer)await page.clock.runFor(16)
        else await settle(page)
        const {changes,inputs}=await page.evaluate(()=>({
          changes:window.changes,inputs:[...document.querySelectorAll('input')].map(el=>({
            label:el.getAttribute('aria-label'),value:el.value,focused:document.activeElement===el,
            raw:el.ariaValueNow,text:el.getAttribute('aria-valuetext'),
            disabled:[...el.parentElement.querySelectorAll('button')].map(b=>b.disabled)
          }))
        }))
        const ax=(await cdp.send('Accessibility.getFullAXTree')).nodes.filter(n=>n.role?.value==='spinbutton')
        assert.equal(inputs.length,4)
        assert.equal(ax.length,4)
        inputs.forEach((v,i)=>{
          assert.equal(v.label,ax[i].name.value)
          assert.equal(v.disabled.length,2)
          v.ax=ax[i].value?.value??null
          v.axText=ax[i].properties.find(p=>p.name==='valuetext')?.value.value??null
        })
        const focus=await page.evaluate(()=>{
          const el=document.activeElement
          const root=el.closest('.fui-SpinButton')
          const label=root?.querySelector('input')?.getAttribute('aria-label')??null
          const button=el.tagName==='BUTTON'&&root?[...root.querySelectorAll('button')].indexOf(el):null
          return {tag:el.tagName,label,button,events:window.focusEvents.splice(0)}
        })
        states.push({action,changes,inputs,focus})
      }
      fs.writeFileSync(root+'/'+theme+'-'+scale+'.json',JSON.stringify({version,browser:browser.version(),points,states},null,2))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
