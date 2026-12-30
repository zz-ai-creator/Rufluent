const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['tag-picker.jsx'],bundle:true,write:false}).outputFiles[0].text
const scenario=process.argv[2]??'--tags'
assert(['--tags','--editing','--pointer','--locked','--button','--caret','--press'].includes(scenario))
async function run(){
  const root=fs.mkdtempSync('../../target/rust/tag-picker-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({locale:"en-US",viewport:{width:480,height:520},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(([dark,locked,useButton])=>Object.assign(window,{dark,locked,useButton}),[theme==="dark",scenario==="--locked",scenario==="--button"])
      await page.addScriptTag({content:code})
      await page.waitForSelector('[role=combobox]')
      await page.addStyleTag({content:'input { caret-animation: manual }'})
      if(scenario!=="--button")assert.equal(await page.locator('input').evaluate(n=>getComputedStyle(n).caretAnimation),'manual')
      const cdp=await page.context().newCDPSession(page)
      const actions=scenario==='--caret'?['start','Tab','Tab','Enter','Space','text:d','ArrowLeft','ArrowLeft','ArrowRight','Escape','Backspace','Home','Backspace','Delete','Tab']:
        scenario==='--button'?['start','Tab','Tab','Enter','ArrowDown','Enter','Escape','ArrowLeft','ArrowRight','Space','Escape','Tab']:
        scenario==='--editing'?['start','Tab','Tab','text:d','ArrowDown','Enter','Escape','Backspace','Tab']:
        scenario==='--press'?['start',[345,90],'down','up',[470,20],[345,90],'down','up',[470,20],'Tab']:
        scenario==='--pointer'?['start',[345,90],'pick',[90,228],'pick',[90,194],'pick',[75,90],'pick',[410,310],'pick']:
        scenario==='--locked'?['start','Tab','Tab','ArrowDown','Enter','ArrowDown','ArrowDown','Enter','Tab']:["start","Tab","Tab","ArrowDown","ArrowDown","Enter","Escape","ArrowDown","Enter","Escape","ArrowLeft","ArrowLeft","ArrowRight","ArrowRight","Backspace","Escape","Tab","Shift+Tab","text:d","Enter","Escape","Tab"]
      for(const [i,action] of actions.entries()){
        if(Array.isArray(action))await page.mouse.move(...action)
        else if(action==='down')await page.mouse.down()
        else if(action==='up')await page.mouse.up()
        else if(action==='pick'){await page.mouse.down();await page.mouse.up()}
        else if(action.startsWith('text:'))await page.keyboard.type(action.slice(5))
        else if(i)await page.keyboard.press(action)
        await settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames',caret:'initial'})
        const dom=await page.evaluate(index=>{
          const boxes=[...document.querySelectorAll('.fui-TagPickerControl,[role=combobox],.fui-TagPickerGroup,.fui-Tag,.fui-TagPickerList,.fui-TagPickerOptionGroup,.fui-TagPickerOption')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect(),css=getComputedStyle(el)
            return {x,y,width,height,cls:el.classList[0],name:el.getAttribute('aria-label'),text:el.textContent,
              bg:css.backgroundColor,border:css.border,padding:css.padding,gap:css.gap,outline:css.outline,radius:css.borderRadius,shadow:css.boxShadow,font:css.font,color:css.color,before:getComputedStyle(el,"::before").content,icons:[...el.querySelectorAll("svg")].map(svg=>({color:getComputedStyle(svg).color,clip:getComputedStyle(svg.parentElement).clipPath,path:svg.firstElementChild.getAttribute("d"),viewBox:svg.getAttribute("viewBox")}))}
          })
          const input=document.querySelector('[role=combobox]')
          return {boxes,selection:[input.selectionStart,input.selectionEnd],value:input.value,trigger:document.querySelector("[role=combobox]").outerHTML,action:index,active:document.activeElement.getAttribute('aria-label')||document.activeElement.textContent,desc:[...document.querySelectorAll('[role=combobox]')].map(el=>document.getElementById(el.getAttribute('aria-activedescendant'))?.textContent??null),history:document.querySelector("#log").textContent}
        },action)
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['group','combobox','menu','listbox','option','menuitemcheckbox','button'].includes(n.role.value)).map(n=>({role:n.role.value,name:n.name?.value,value:n.value?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        if(scenario==='--press'){
          dom.strokes=await page.locator('.fui-TagPickerControl').evaluate(el=>{
            const style=getComputedStyle(el)
            return [style.borderLeftColor,style.borderBottomColor,getComputedStyle(el,'::after').borderBottomColor,
              el.matches(':focus-within'),el.matches(':active'),el.matches(':hover')]
          })
        }
        states.push({hashes,...dom,ax})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,scenario,browser:browser.version(),states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
