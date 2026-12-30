const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const {observeStatus}=require('./choice_history.cjs')
const status=process.argv[2]==='--status'
assert.equal(process.argv.length,status?3:2)
const code=require('esbuild').buildSync({entryPoints:['checkboxes.jsx'],bundle:true,write:false}).outputFiles[0].text

async function run(){
  const root=fs.mkdtempSync('../../target/rust/checkboxes-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try {
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({offline:true,viewport:{width:320,height:544},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('input')
      const states={}
      async function record(name){
        const history=status?await observeStatus(page,false):null
        const frames=await capture(page,root+'/'+key+'-'+name+'.png',{store:root+'/frames'})
        const rows=await page.locator('input').evaluateAll(inputs=>inputs.map(input=>{
          const box=node=>{
            if(!node)return null
            const {x,y,width,height}=node.getBoundingClientRect()
            return {x,y,width,height}
          }
          const parent=input.parentElement,label=input.labels[0],icon=parent.querySelector('.fui-Checkbox__indicator')
          const css=getComputedStyle(icon),outline=getComputedStyle(parent)
          return {label:label?.firstChild.textContent||input.getAttribute('aria-label'),
            input:box(input),root:box(parent),caption:box(label),indicator:box(icon),
            checked:input.checked,mixed:input.indeterminate,disabled:input.disabled,required:input.required,
            focused:document.activeElement===input,fill:css.backgroundColor,border:css.borderTopColor,
            color:css.color,ink:outline.color,outline:outline.outline,radius:outline.borderRadius}
        }))
        assert.equal(rows.length,11)
        states[name]={...(history?{history}:{}),rows,frames,events:await page.evaluate(()=>window.events)}
      }
      await record('rest')
      await page.keyboard.press('Tab')
      await record('focus')
      await page.keyboard.press('Space')
      await record('checked')
      await page.keyboard.press('Tab')
      await page.keyboard.press('Tab')
      await page.keyboard.press('Space')
      await record('resolved')
      await page.locator('label').filter({hasText:'Before'}).click()
      await record('before')
      const locked=page.getByRole('checkbox',{name:'Locked'})
      await locked.click()
      await locked.click()
      await record('reject')
      await page.keyboard.press('Tab')
      await record('skip')
      assert.equal(states.skip.rows[10].focused,true)
      assert.deepEqual(states.skip.events,[['Updates',true],['Partial',true],['Before',true],['Locked',true],['Locked',true]])
      const options=page.getByRole('checkbox',{name:'Options'})
      await options.evaluate(input=>{
        window.nativeEvents=[]
        for(const name of ['input','change']){
          input.parentElement.addEventListener(name,event=>window.nativeEvents.push([name,event.target.checked]))
        }
        input.parentElement.addEventListener('click',event=>event.preventDefault(),{once:true})
      })
      await page.keyboard.press('Space')
      assert.equal(await options.isChecked(),false)
      assert.deepEqual(await page.evaluate(()=>window.nativeEvents),[])
      const canceledReact=await page.evaluate(()=>window.events)
      await page.keyboard.press('Space')
      assert.equal(await options.isChecked(),true)
      const events=await page.evaluate(()=>window.events)
      const nativeEvents=await page.evaluate(()=>window.nativeEvents)
      assert.deepEqual(nativeEvents,[['input',true],['change',true]])
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states,canceledReact,events,nativeEvents},null,2))
      await page.close()
    }
  } finally {await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
