const assert = require('node:assert/strict')
const fs = require('node:fs')
const {chromium} = require('playwright-core')
const {capture,settle} = require('./stable.cjs')
const version = require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code = require('esbuild').buildSync({
  entryPoints:['table_resize_direction.jsx'],bundle:true,write:false,
}).outputFiles[0].text
const viewport = {width:440,height:240}

async function measure(page,root,key) {
  await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
  await page.evaluate(dark=>window.dark=dark,key.startsWith('dark'))
  await page.addScriptTag({content:code})
  const handle=page.locator('.fui-TableResizeHandle')
  await handle.waitFor({state:'attached'})
  await settle(page)
  const cdp=await page.context().newCDPSession(page)
  const states=[]
  for(let i=0;i<4;i++){
    const provider=['ltr','rtl','rtl','ltr'][i], local=['ltr','rtl','ltr','rtl'][i]
    const setup=i?['Shift+Tab','Enter','Tab']:['Tab','Tab']
    for(const step of [setup,['Enter'],['ArrowRight'],['Shift+ArrowLeft'],['Shift+ArrowRight'],
      ['ArrowLeft'],['Escape'],'hover','leave']){
      const actions=[]
      if(Array.isArray(step)){
        for(const k of step){
          await page.keyboard.press(k)
          actions.push({key:k})
        }
      }else{
        const box=await handle.boundingBox()
        const point=step==='hover'?[box.x+8,Math.floor(box.y+box.height/2)]:[8,210]
        await page.mouse.move(...point)
        actions.push({pointerMove:point})
      }
      await settle(page)
      const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png')
      const state=await handle.evaluate(h=>{
        const box=e=>{
          const {x,y,width,height}=e.getBoundingClientRect()
          return [x,y,width,height]
        }
        const stripe=getComputedStyle(h,'::after')
        const table=h.closest('table')
        return {
          provider:h.closest('.fui-FluentProvider').dir,local:getComputedStyle(table).direction,
          boxes:[table,...table.querySelectorAll('th,td'),h].map(box),
          text:[...table.querySelectorAll('th,td')].map(el=>el.textContent),
          handle:{opacity:Number(getComputedStyle(h).opacity),hidden:h.ariaHidden,
            hover:h.matches(':hover'),value:h.ariaValueText,label:h.ariaLabel,
            rule:[stripe.left,stripe.right,stripe.width,stripe.backgroundColor]},
          focus:document.activeElement===h?h.ariaLabel:document.activeElement.textContent,
        }
      })
      assert.equal(state.provider,provider)
      assert.equal(state.local,local)
      assert.equal(state.handle.hover,step==='hover')
      state.ax=(await cdp.send('Accessibility.getFullAXTree')).nodes
        .filter(n=>!n.ignored && ['separator','columnheader'].includes(n.role.value))
        .map(n=>({role:n.role.value,name:n.name?.value,
          attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
      states.push({...state,actions,hashes})
    }
  }
  return states
}

async function run(){
  const root=fs.mkdtempSync('../../target/rust/table-resize-direction-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale
      for(let attempt=1;attempt<=6;attempt++){
        const page=await browser.newPage({offline:true,viewport,deviceScaleFactor:scale,reducedMotion:'reduce'})
        try{
          const states=await measure(page,root,key)
          fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,chrome:browser.version(),
            viewport,theme,scale,states},null,2))
          console.log(key,states.length)
          break
        }catch(error){
          if(attempt===6 || !error.message.startsWith('Unstable Web capture:'))throw error
          console.error(key,attempt,error.message)
        }finally{await page.close()}
      }
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
