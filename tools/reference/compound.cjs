const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=JSON.parse(fs.readFileSync('node_modules/@fluentui/react-components/package.json')).version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['compound.jsx'],bundle:true,write:false,minify:true}).outputFiles[0].text
async function run(){
  const root='../../target/compound'
  fs.mkdirSync(root,{recursive:true})
  const browser=await chromium.launch({channel:'chrome',headless:true})
  const report={version,browser:browser.version(),cases:{}}
  try{
    for(const scheme of ['light','dark']) for(const scale of [1,2]){
      const page=await browser.newPage({viewport:{width:320,height:640},deviceScaleFactor:scale})
      await page.setContent('<body style="margin:0"><main></main></body>')
      await page.evaluate(v=>window.scheme=v,scheme)
      await page.addScriptTag({content:code})
      await page.waitForSelector('button')
      const key=scheme+'-'+scale
      const states={}
      async function sample(state){
        const before=await page.locator('button').first().evaluate(el=>({
          focused:el===document.activeElement,focusVisible:el.matches(':focus-visible'),
          fluentFocus:el.hasAttribute('data-fui-focus-visible'),active:el.matches(':active'),
          border:getComputedStyle(el).borderTopColor
        }))
        const hashes=await capture(page,root+'/'+key+'-'+state+'.png')
        const rows=await page.locator('button').evaluateAll(nodes=>nodes.map(el=>{
          const content=el.querySelector('.fui-CompoundButton__contentContainer')
          const secondary=el.querySelector('.fui-CompoundButton__secondaryContent')
          const icon=el.querySelector('.fui-CompoundButton__icon')
          function box(node){
            if(!node)return null
            const {x,y,width,height}=node.getBoundingClientRect()
            return {x,y,width,height}
          }
          const css=getComputedStyle(el)
          return {focused:el===document.activeElement,focusVisible:el.matches(':focus-visible'),
            fluentFocus:el.hasAttribute('data-fui-focus-visible'),active:el.matches(':active'),
            border:css.borderTopColor,label:content.firstChild.textContent,detail:secondary.textContent,box:box(el),
            secondary:box(secondary),icon:box(icon),weight:css.fontWeight,size:css.fontSize,
            detailWeight:getComputedStyle(secondary).fontWeight,detailSize:getComputedStyle(secondary).fontSize,
            color:css.color,detailColor:getComputedStyle(secondary).color,disabled:el.disabled}
        }))
        assert.equal(rows.length,8)
        states[state]={hashes,rows,before,held:await page.evaluate(()=>!!(window.buttonsHeld&1))}
      }
      await page.evaluate(()=>{
        window.buttonsHeld=0
        for(const event of ['pointerdown','pointermove','pointerup','pointercancel'])
          document.addEventListener(event,e=>{window.buttonsHeld=e.buttons},true)
      })
      await sample('rest')
      const trace=[]
      for(const input of ['Tab','Enter','Tab','Space','Shift+Tab']){
        await page.keyboard.press(input)
        trace.push(await page.evaluate(key=>({key,focus:document.activeElement.querySelector('.fui-CompoundButton__contentContainer').firstChild.textContent,actions:window.actions.slice()}),input))
      }
      assert.deepEqual(trace.at(-1).actions,['Create','Import'])
      await sample('focus')
      await page.locator('button').nth(0).hover()
      await sample('hover')
      await page.mouse.down()
      await sample('press')
      await page.mouse.up()
      const actions=await page.evaluate(()=>window.actions)
      assert.deepEqual(actions,['Create','Import','Create'])
      const modality=[]
      const first=page.locator('button').first()
      async function read(stage){
        const hashes=await capture(page,root+'/'+key+'-modality-'+stage+'.png')
        modality.push({...await first.evaluate((el,stage)=>({
          stage,focused:el===document.activeElement,css:el.matches(':focus-visible'),
          fluent:el.hasAttribute('data-fui-focus-visible'),active:el.matches(':active'),
          held:!!(window.buttonsHeld&1),actions:window.actions.length
        }),stage),hashes})
      }
      await read('release')
      await page.keyboard.press('ArrowRight')
      await read('arrow')
      await page.mouse.down()
      await read('repeat')
      await page.mouse.move(310,630)
      await read('outside')
      await page.mouse.up()
      await read('cancel')
      await first.click()
      await read('click')
      await page.keyboard.press('Tab')
      await read('leave')
      await page.keyboard.press('Shift+Tab')
      await read('return')
      report.cases[key]={states,trace,actions,modality}
      await page.close()
    }
    fs.writeFileSync('../../target/compound/compound-react.json',JSON.stringify(report,null,2)+'\n')
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
