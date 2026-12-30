const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const fluent=process.argv.includes('--fluent')
assert.deepEqual(process.argv.slice(2),fluent?['--fluent']:[])
const helper=fluent?require('./helper_button.cjs'):null
const code=require('esbuild').buildSync({entryPoints:['sliders.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run(){
  const root=fs.mkdtempSync(fluent?'../../target/rust/sliders-fluent-web-':'../../target/rust/sliders-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:272,height:464},deviceScaleFactor:scale,...(fluent?{colorScheme:theme,offline:true}:{})})
      const key=theme+'-'+scale
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      if(fluent)await helper.observe(page)
      await page.addScriptTag({content:code})
      await page.waitForSelector('input[type=range]',{state:'attached'})
      const steps=[]
      async function record(action,frame,hit=null){
        const frames=frame?await capture(page,root+'/'+key+'-'+frame+'.png',{store:root+'/frames'}):undefined
        const rows=await page.locator('input').evaluateAll(inputs=>inputs.map(el=>{
          const box=n=>{const {x,y,width,height}=n.getBoundingClientRect();return {x,y,width,height}}
          const root=el.parentElement,rail=el.nextElementSibling,thumb=rail.nextElementSibling
          const css=getComputedStyle(el)
          return {label:el.getAttribute('aria-label'),value:el.valueAsNumber,min:Number(el.min || 0),
            max:Number(el.max || 100),step:Number(el.step || 1),stepAttribute:el.getAttribute('step'),disabled:el.disabled,focused:el===document.activeElement,
            orientation:el.getAttribute('aria-orientation'),direction:css.direction,writing:css.writingMode,
            root:box(root),input:box(el),rail:box(rail),thumb:box(thumb)}
        }))
        assert.equal(rows.length,7)
        const meta={action,frame,frames,rows,log:await page.evaluate(()=>window.log)}
        if(fluent){
          const move=action?.pointerDown||action?.clickAt
          const consumed=move?[{pointerMove:move},action]:action?[action]:[]
          Object.assign(meta,{hit,consumed},await helper.controls(page))
          helper.checkSlider(meta)
        }
        steps.push(meta)
      }
      await record(null,'rest')
      async function press(key,frame){
        await page.keyboard.press(key)
        await record({key},frame)
      }
      await press('Tab','focus')
      for(const k of ['ArrowRight','ArrowDown','PageUp','PageDown','End','Home'])await press(k)
      await press('Tab','small')
      assert(steps.at(-1).rows[2].focused)
      for(const name of ['Volume','Gain']){
        const row=steps[0].rows.find(r=>r.label===name)
        if(name==='Gain'){
          await page.locator('input[aria-label="Gain"]').focus()
          await record({focus:name})
          for(const k of ['ArrowUp','ArrowRight','ArrowLeft','ArrowDown','Home','End'])await press(k)
        }
        const {x,y,width,height}=row.input
        const point=f=>name==='Gain'?[x+width/2,y+height*f]:[x+width*f,y+height/2]
        for(const [action,f] of [['pointerDown',.25],['pointerMove',.5],['pointerMove',.75],['pointerUp',.75]]){
          const xy=point(f).map(Math.round)
          if(action!=='pointerUp')await page.mouse.move(...xy)
          if(action==='pointerDown')await page.mouse.down()
          if(action==='pointerUp')await page.mouse.up()
          await record({[action]:xy},action==='pointerUp'?name:undefined)
        }
      }
      await page.locator('input[aria-label="Rejected"]').focus()
      await record({focus:'Rejected'})
      await press('ArrowRight')
      await press('ArrowRight','retry')
      assert.equal(steps.at(-1).rows[4].value,30)
      async function toggle(frame){
        const button=page.getByRole('button',{name:'Change step'})
        const rect=await button.boundingBox()
        // Preserve the original native pointer route when changing the helper.
        const xy=fluent?[146,239]:[Math.round(rect.x+rect.width/2),Math.round(rect.y+rect.height/2)]
        await page.mouse.move(...xy)
        let hit=null
        if(fluent){
          hit=await page.evaluate(p=>document.elementFromPoint(...p)?.closest('button')?.textContent,xy)
          assert.equal(hit,'Change step')
          await page.mouse.down()
          await page.mouse.up()
        }else await page.mouse.click(...xy)
        await record({clickAt:xy},frame,hit)
      }
      await toggle('coarse')
      assert.equal(steps.at(-1).rows[0].step,2.5)
      assert.equal(steps.at(-1).rows[5].step,2)
      for(const name of ['Volume','Gain']){
        await page.locator('input[aria-label="'+name+'"]').focus()
        await record({focus:name})
        await press(name==='Volume'?'ArrowLeft':'ArrowUp','step-'+name)
      }
      assert.equal(steps.at(-1).rows[0].value,5)
      assert.equal(steps.at(-1).rows[5].value,-1)
      await toggle('fine')
      assert.equal(steps.at(-1).rows[0].step,.5)
      assert.equal(steps.at(-1).rows[5].step,1)
      if(fluent){
        assert.equal(steps.length,33)
        assert.equal(steps.at(-1).log.length,62)
        assert.equal(steps.filter(s=>s.frame).length,10)
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),steps},null,2))
      await page.close()
      console.log(key,steps.length)
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
