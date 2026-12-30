const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
assert.equal(require('./node_modules/@fluentui/react-components/package.json').version,'9.75.0')
const choices=process.argv.includes('--choices')
const code=require('esbuild').buildSync({entryPoints:[choices?'toolbar_choices.jsx':'toolbars.jsx'],bundle:true,write:false}).outputFiles[0].text
const keys=choices?['Tab','ArrowRight','Space','Home','Enter','End','Space','Enter','ArrowLeft','Enter','Tab','Space','Enter','Shift+Tab','hover','down','up']:['Tab','ArrowRight','Enter','ArrowDown','Space','ArrowRight','ArrowUp','Home','End','Tab','ArrowLeft','Tab','Tab','ArrowDown','ArrowRight','Enter','ArrowDown','Shift+Tab','Shift+Tab','Shift+Tab','hover','down','up']
async function run(){
  const root=fs.mkdtempSync(choices?'../../target/rust/toolbar-choices-web-':'../../target/rust/toolbars-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({viewport:{width:480,height:360},deviceScaleFactor:scale})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(d=>window.dark=d,theme==='dark')
      await page.addScriptTag({content:code})
      await page.waitForSelector('[role=toolbar]')
      await settle(page)
      const states=[]
      for(const action of ['start',...keys]){
        if(action==='hover') await page.getByRole('button',{name:choices?'Bold':'Copy'}).hover()
        else if(action==='down'||action==='up') await page.mouse[action]()
        else if(action!=='start') await page.keyboard.press(action)
        const hashes=await capture(page,root+'/'+key+'-'+states.length+'.png',{store:root+'/frames'})
        const state=await page.evaluate((choices)=>({
          ...(choices?{values:[...document.querySelectorAll('button')].map(b=>b.getAttribute('aria-pressed')??b.getAttribute('aria-checked'))}:{}),
          focus:document.activeElement.matches('button')?document.activeElement.innerText:null,
          history:document.getElementById('log').textContent,
          boxes:[...document.querySelectorAll('[role=toolbar],.fui-ToolbarGroup,[role=separator],button')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect()
            return {role:el.getAttribute('role')||el.localName,name:el.getAttribute('aria-label')|| (el.matches('button')?el.innerText:''),orientation:el.getAttribute('aria-orientation')||'horizontal',disabled:!!el.disabled,x,y,width,height}
          })
        }),choices)
        assert.equal(state.boxes.length,choices?9:19)
        states.push({action,hashes,...state})
        if(states.length===1)console.log(key,state.boxes.map(b=>[b.name||b.role,b.x,b.y,b.width,b.height]))
      }
      console.log(states.map(s=>s.focus).join('/'),states.at(-1).history)
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify(states))
      await page.close()
    }
  } finally{await browser.close()}
}
run().catch(error=>{console.error(error);process.exitCode=1})
