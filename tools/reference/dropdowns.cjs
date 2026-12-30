const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['dropdowns.jsx'],bundle:true,write:false}).outputFiles[0].text
const styles=process.argv.includes('--styles')
const controlled=process.argv.includes('--controlled')
const selection=process.argv.includes('--selection')
assert([controlled,styles,selection].filter(Boolean).length<=1)
async function run(){
  const prefix=selection?'dropdown-selection':controlled?'dropdown-control':styles?'dropdown-styles':'dropdowns'
  const root=fs.mkdtempSync('../../target/rust/'+prefix+'-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({locale:"en-US",viewport:{width:styles?572:480,height:styles?420:520},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==="dark")
      await page.evaluate(mode=>window.styles=mode,styles)
      await page.evaluate(mode=>window.controlled=mode,controlled)
      await page.evaluate(mode=>window.selection=mode,selection)
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Dropdown')
      const cdp=await page.context().newCDPSession(page)
      const actions=styles?['start','Tab','Tab','Tab','Tab','Tab','Tab','Tab','Tab','Tab','Tab','Tab','Tab','Shift+Tab']:["start","Tab","Tab","Enter","ArrowDown","ArrowDown","Enter","ArrowDown","Enter","Space","Home","Escape","ArrowUp","Home","Space","Tab","Shift+Tab",[110,88],"pick",[98,160],"pick",[110,88],"pick",[76,40],"pick"]
      const plan=selection?["start","Tab","Tab","Enter","Enter","ArrowDown","ArrowDown","Enter","ArrowDown","End","Enter","Tab","Enter","Shift+Tab","Enter","Escape","Space","Home","Enter",[110,88],"pick",[98,160],"pick","Tab","Enter"]:actions
      for(const [i,action] of plan.entries()){
        if(Array.isArray(action))await page.mouse.move(...action)
        else if(action==='pick'){await page.mouse.down();await page.mouse.up()}
        else if(i)await page.keyboard.press(action)
        await settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames'})
        const dom=await page.evaluate(index=>{
          const boxes=[...document.querySelectorAll('.fui-Dropdown,.fui-Dropdown__button,.fui-Dropdown__expandIcon,.fui-Listbox,.fui-Option,.fui-Option__checkIcon')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect(),css=getComputedStyle(el)
            return {x,y,width,height,cls:el.classList[0],name:el.getAttribute('aria-label'),text:el.textContent,
              bg:css.backgroundColor,border:css.border,padding:css.padding,gap:css.gap,outline:css.outline,radius:css.borderRadius,shadow:css.boxShadow,font:css.font,color:css.color,before:getComputedStyle(el,"::before").content,icons:[...el.querySelectorAll("svg")].map(svg=>({color:getComputedStyle(svg).color,clip:getComputedStyle(svg.parentElement).clipPath,path:svg.firstElementChild.getAttribute("d"),viewBox:svg.getAttribute("viewBox")}))}
          })
          return {boxes,trigger:document.querySelector("[role=combobox]").outerHTML,action:index,active:document.activeElement.getAttribute('aria-label')||document.activeElement.textContent,desc:[...document.querySelectorAll('[role=combobox]')].map(el=>document.getElementById(el.getAttribute('aria-activedescendant'))?.textContent??null),history:document.querySelector("#log").textContent}
        },action)
        const {nodes}=await cdp.send('Accessibility.getFullAXTree')
        const ax=nodes.filter(n=>!n.ignored&&['combobox','menu','listbox','option','menuitemcheckbox','button'].includes(n.role.value)).map(n=>({role:n.role.value,name:n.name?.value,value:n.value?.value,attrs:Object.fromEntries((n.properties||[]).map(p=>[p.name,p.value.value]))}))
        states.push({hashes,...dom,ax})
      }
      fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,browser:browser.version(),states}))
      await page.close()
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
