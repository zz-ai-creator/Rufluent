const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const {observeStatus}=require('./choice_history.cjs')
const status=process.argv[2]==='--status'
assert.equal(process.argv.length,status?3:2)
const code=require('esbuild').buildSync({entryPoints:['radios.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run(){
  const root=fs.mkdtempSync('../../target/rust/radios-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({offline:true,viewport:{width:400,height:440},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('input')
      const states={}
      async function record(name){
        const history=status?await observeStatus(page,true):null
        const frames=await capture(page,root+'/'+key+'-'+name+'.png',{store:root+'/frames'})
        const {rows,groups,events}=await page.evaluate(()=>{
          function box(el){
            const {x,y,width,height}=el.getBoundingClientRect()
            return {x,y,width,height}
          }
          const groups=Array.from(document.querySelectorAll('[role=radiogroup]'),group=>({
            name:group.getAttribute('aria-label'),box:box(group),required:group.getAttribute('aria-required')
          }))
          const rows=Array.from(document.querySelectorAll('input'),input=>{
            const label=input.labels[0]
            const root=input.parentElement
            const indicator=root.querySelector('.fui-Radio__indicator')
            return {label:label.firstChild.textContent,group:input.name,value:input.value,
              input:box(input),caption:box(label),root:box(root),indicator:box(indicator),
              disabled:input.disabled,checked:input.checked,required:input.required,focused:input===document.activeElement}
          })
          return {rows,groups,events:window.events}
        })
        assert.equal(groups.length,4)
        assert.equal(rows.length,11)
        states[name]={...(history?{history}:{}),rows,groups,frames,events}
      }
      await record('rest')
      for(const [name,key] of [['focus','Tab'],['skip','ArrowDown'],['wrap','ArrowRight'],['next','Tab'],['controlled','ArrowLeft']]){
        await page.keyboard.press(key)
        await record(name)
      }
      const edit=page.locator('label').filter({hasText:'Edit'})
      await edit.click()
      await edit.click()
      await record('reject')
      await page.keyboard.press('Tab')
      await record('override')
      await page.keyboard.press('Space')
      await page.keyboard.press('Tab')
      await page.keyboard.press('Space')
      await record('standalone')
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(()=>window.noDefault=true)
      await page.addScriptTag({content:code})
      await page.waitForSelector('input')
      const selection=[]
      for(const action of [null,'Tab','Space','ArrowDown','ArrowUp']){
        if(action)await page.keyboard.press(action)
        selection.push(await page.evaluate(()=>{
          const inputs=[...document.querySelectorAll('input[name=format]')]
          return {actionCount:window.events.length,checked:inputs.find(i=>i.checked)?.value??null,
            focus:inputs.find(i=>i===document.activeElement)?.value??null}
        }))
      }
      assert.deepEqual(selection.map(s=>s.checked),[null,null,'','csv',''])
      assert.deepEqual(selection.map(s=>s.actionCount),[0,0,1,2,3])
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states,selection},null,2))
      console.log(key,states.standalone.events)
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
