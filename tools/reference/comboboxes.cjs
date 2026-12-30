const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture,settle}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const freeform=process.argv[2]==='--freeform'
const code=require('esbuild').buildSync({entryPoints:[freeform?'combobox_freeform.jsx':'comboboxes.jsx'],bundle:true,write:false}).outputFiles[0].text
const edits=process.argv[2]==='--editing'
assert.equal(process.argv.length,edits||freeform?3:2)
async function run(){
  const root=fs.mkdtempSync(freeform?'../../target/rust/combo-free-web-':edits?'../../target/rust/combo-edits-web-':'../../target/rust/comboboxes-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark']) for(const scale of [1,2]){
      const key=theme+'-'+scale,states=[]
      const page=await browser.newPage({locale:"en-US",viewport:{width:480,height:520},deviceScaleFactor:scale,reducedMotion:'reduce'})
      await page.context().setOffline(true)
      await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
      await page.evaluate(dark=>window.dark=dark,theme==="dark")
      await page.addScriptTag({content:code})
      await page.waitForSelector('.fui-Combobox')
      await page.addStyleTag({content:'input { caret-animation: manual }'})
      assert.equal(await page.locator('input').evaluate(n=>getComputedStyle(n).caretAnimation),'manual')
      const cdp=await page.context().newCDPSession(page)
      const actions=freeform?[
          "start", "Tab", "Tab", "text:x", "Escape", "Tab", "Tab",
          "Shift+Tab", "Shift+Tab", "ArrowDown", "Enter", "Control+a", "text:b", "Enter",
          "Control+a", "text:q", "Escape", "Control+a", "text:c", "Enter", "Escape",
          "Control+a", "text:d", "Escape",
          [253, 88], "pick", [5, 5], "Escape",
          [98, 88], "pick", [5, 5], "Escape",
          "Control+a", "text:z", [253, 88], "pick", [253, 88], "pick", [5, 5],
          "Tab", "Tab", "Shift+Tab", "Shift+Tab", "Shift+Tab", "Space",
          "Tab", "Control+a", "text:d", "Escape",
          [253, 88], "pick", [5, 5], "Escape",
          [98, 88], "pick", [5, 5], "Escape",
          "Control+a", "text:y", "Escape", "ArrowDown", "Enter",
          "Control+a", "Backspace", "Tab", "Tab",
      ]:edits?["start","Tab","Tab","Enter","ArrowDown","Space","Control+a","text:q","Escape","Enter","End","Enter","Control+a","Backspace","text:d","ArrowLeft","ArrowRight","ArrowDown","Space","Control+a","text:am","ArrowLeft","Escape","Tab","Shift+Tab","Control+a","text:Blue","Tab","Shift+Tab","ArrowDown","Home","Escape"]:["start","Tab","Tab","ArrowDown","ArrowDown","Enter","Control+a","text:b","text:l","ArrowDown","Enter","ArrowDown","End","Enter","Escape","Tab","Shift+Tab","Control+a","text:am","Enter",[110,88],"pick",[90,160],"pick",[76,40],"pick"]
      for(const [i,action] of actions.entries()){
        if(Array.isArray(action))await page.mouse.move(...action)
        else if(action==='pick'){await page.mouse.down();await page.mouse.up()}
        else if(action.startsWith('text:'))await page.keyboard.type(action.slice(5))
        else if(i)await page.keyboard.press(action)
        await settle(page)
        const hashes=await capture(page,root+'/'+key+'-'+i+'.png',{store:root+'/frames',caret:'initial'})
        const dom=await page.evaluate(index=>{
          const boxes=[...document.querySelectorAll('.fui-Combobox,.fui-Combobox__input,.fui-Combobox__expandIcon,.fui-Listbox,.fui-Option,.fui-Option__checkIcon')].map(el=>{
            const {x,y,width,height}=el.getBoundingClientRect(),css=getComputedStyle(el)
            return {x,y,width,height,cls:el.classList[0],name:el.getAttribute('aria-label'),text:el.textContent,
              bg:css.backgroundColor,border:css.border,padding:css.padding,gap:css.gap,outline:css.outline,radius:css.borderRadius,shadow:css.boxShadow,font:css.font,color:css.color,before:getComputedStyle(el,"::before").content,icons:[...el.querySelectorAll("svg")].map(svg=>({color:getComputedStyle(svg).color,clip:getComputedStyle(svg.parentElement).clipPath,path:svg.firstElementChild.getAttribute("d"),viewBox:svg.getAttribute("viewBox")}))}
          })
          const input=document.querySelector('[role=combobox]')
          return {boxes,selection:[input.selectionStart,input.selectionEnd],value:input.value,trigger:document.querySelector("[role=combobox]").outerHTML,action:index,active:document.activeElement.getAttribute('aria-label')||document.activeElement.textContent,desc:[...document.querySelectorAll('[role=combobox]')].map(el=>document.getElementById(el.getAttribute('aria-activedescendant'))?.textContent??null),history:document.querySelector("#log").textContent}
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
