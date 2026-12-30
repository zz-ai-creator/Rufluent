const fs=require('node:fs')
const assert=require('node:assert/strict')
const {chromium}=require('playwright-core')
const {capture}=require('./stable.cjs')
const version=require('./node_modules/@fluentui/react-components/package.json').version
assert.equal(version,'9.75.0')
const code=require('esbuild').buildSync({entryPoints:['tag-picker-details.jsx'],bundle:true,write:false}).outputFiles[0].text
const viewport={width:728,height:472}

async function measure(page,key,root){
  await page.setContent('<!doctype html><body style="margin:0"><div id="app"></div></body>')
  await page.evaluate(dark=>window.dark=dark,key.startsWith('dark'))
  await page.addScriptTag({content:code})
  await page.waitForSelector('[role=combobox]')
  const cdp=await page.context().newCDPSession(page)
  const cycle=['Tab','Enter','ArrowDown','ArrowDown','ArrowDown','ArrowDown','Enter','Escape']
  const states=[]
  for(const [index,action] of [...cycle,...cycle].entries()){
    await page.keyboard.press(action)
    const hashes=await capture(page,root+'/'+key+'-'+index+'.png',{store:root+'/frames'})
    const dom=await page.evaluate(()=>{
      function box(node){
        const {x,y,width,height}=node.getBoundingClientRect()
        return [x,y,width,height]
      }
      const triggers=Array.from(document.querySelectorAll('[role=combobox]'),el=>({
        box:box(el),name:el.getAttribute('aria-label'),focus:document.activeElement===el,
        expanded:el.getAttribute('aria-expanded')==='true',
        active:document.getElementById(el.getAttribute('aria-activedescendant'))?.querySelector('.title')?.textContent??null,
      }))
      const list=Array.from(document.querySelectorAll('.fui-Listbox')).find(el=>el.getBoundingClientRect().height)
      const rows=list?Array.from(list.querySelectorAll('[role=option]'),el=>{
        const parts={row:box(el)}
        const text={}
        for(const [name,selector] of Object.entries({media:'.fui-TagPickerOption__media',
              avatar:'.fui-Avatar',title:'.title',detail:'.fui-TagPickerOption__secondaryContent'})){
          const child=el.querySelector(selector)
          if(child){parts[name]=box(child);text[name]=child.textContent}
        }
        return {parts,text,disabled:el.getAttribute('aria-disabled')==='true',selected:el.getAttribute('aria-selected')}
      }):[]
      return {triggers,rows,list:list?box(list):null,dir:list?getComputedStyle(list).direction:null,
        requests:Array.from(document.querySelectorAll('.log'),el=>el.textContent)}
    })
    const {nodes}=await cdp.send('Accessibility.getFullAXTree')
    const ax=nodes.filter(n=>!n.ignored&&['combobox','option','listbox'].includes(n.role.value)).map(n=>{
      const props=Object.fromEntries(n.properties.map(v=>[v.name,v.value.value]))
      return [n.role.value,n.name.value,!!props.focused,!!props.disabled,props.selected??null]
    })
    states.push({action,hashes,...dom,ax})
  }
  return states
}

async function run(){
  const root=fs.mkdtempSync('../../target/rust/tag-details-web-')
  console.log(root)
  const browser=await chromium.launch({channel:'chrome',headless:true})
  try{
    for(const theme of ['light','dark'])for(const scale of [1,2]){
      const key=theme+'-'+scale
      const page=await browser.newPage({offline:true,viewport,deviceScaleFactor:scale,locale:'en-US',reducedMotion:'reduce'})
      try{
        const states=await measure(page,key,root)
        fs.writeFileSync(root+'/'+key+'.json',JSON.stringify({version,theme,scale,viewport,chrome:browser.version(),states},null,2))
        console.log(key,states.length)
      }finally{await page.close()}
    }
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
